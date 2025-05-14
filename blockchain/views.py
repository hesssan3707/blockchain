from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django_celery_beat.models import PeriodicTask
from blockchain.models import Blockchain
from blockchain.serializers import BlockchainToggleSerializer,AllBlockchainsToggleSerializer

class UpdateBlockchainView(APIView):
    def put(self, request):
        key = request.data.get("key")
        value = request.data.get("value")

        setting, created = Setting.objects.get_or_create(key=key)
        serializer = SettingSerializer(
            setting, data={"key": key, "value": value}, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
            return Response(
                {
                    "data": serializer.data,
                    "message": "System Settings Updated successfully",
                    "status": response_status,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "data": None,
                "errors": serializer.errors,
                "message": "اطلاعات وارد شده معتبر نیست",
                "status": status.HTTP_400_BAD_REQUEST,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

class ToggleBlockchainStatusView(APIView):
    def post(self, request):
        serializer = BlockchainToggleSerializer(data=request.data)
        if serializer.is_valid():
            symbol = serializer.validated_data["symbol"].upper()
            is_active = serializer.validated_data["is_active"]
            blockchain = Blockchain.objects.filter(name__iexact=symbol)
            periodicTask = PeriodicTask.objects.filter(name__iexact='get_'+symbol+'_blocks')

            if not blockchain.exists():
                return Response({
                    "data": None,
                    "message": "زیرساخت شبکه مورد نظر اماده نیست",
                    "status": 404
                },status=status.HTTP_404_NOT_FOUND)

            if is_active:
                blockchain.update(is_active=True)
                periodicTask.update(enabled=True)
                msg = "شبکه مورد نظر فعال شد"
            else:
                blockchain.update(is_active=False)
                periodicTask.update(enabled=False)
                msg = "شبکه مورد نظر غیر فعال شد"

            return Response({
                "data": None,
                "message": msg,
                "status": 200
            },status=status.HTTP_200_OK)
        return Response({
            "data": None,
            "message": "اطلاعات وارد شده معتبر نیست",
            "status": 400,
            "errors": serializer.errors
        },status=status.HTTP_400_BAD_REQUEST)

class ToggleAllBlockchainsStatusView(APIView):
    def post(self, request):
        serializer = AllBlockchainsToggleSerializer(data=request.data)
        if serializer.is_valid():
            is_active = serializer.validated_data["is_active"]

            # همه بلاک‌چین‌ها رو بگیریم
            blockchains = Blockchain.objects.all()

            for blockchain in blockchains:
                if blockchain.is_active != is_active:
                    # اگر وضعیت متفاوت بود، بروزرسانی کن
                    blockchain.is_active = is_active
                    blockchain.save()

                    # تسک مرتبط با نام get_{SYMBOL}_blocks
                    task_name = f"get_{blockchain.name.lower()}_blocks"
                    PeriodicTask.objects.filter(name__iexact=task_name).update(enabled=is_active)

            msg = "تمام شبکه‌ها فعال شدند." if is_active else "تمام شبکه‌ها غیر‌فعال شدند."

            return Response({
                "data": None,
                "message": msg,
                "status": 200
            }, status=status.HTTP_200_OK)

        return Response({
            "data": None,
            "message": "اطلاعات وارد شده معتبر نیست",
            "status": 400,
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
