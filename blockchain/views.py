from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django_celery_beat.models import PeriodicTask
from blockchain.models import Blockchain
from blockchain.utils import *
from blockchain.serializers import BlockchainToggleSerializer,AllBlockchainsToggleSerializer

class GetBlockchainView(APIView):
    def get(self, request):
        blockchains = Blockchain.objects.all().values("id", "name", "is_active","bpm", "created_at")
        return Response(
            {
                "data": blockchains,
                "errors": '',
                "message": "دریافت اطلاعات موفق",
                "status": status.HTTP_200_OK,
            },
            status=status.HTTP_200_OK,
        )

class ToggleBlockchainStatusView(APIView):
    def post(self, request):
        serializer = BlockchainToggleSerializer(data=request.data)
        if serializer.is_valid():
            symbol = serializer.validated_data["symbol"].upper()
            is_active = serializer.validated_data["is_active"]
            blockchain = Blockchain.objects.filter(name__iexact=symbol)

            if not blockchain.exists():
                return Response({
                    "data": None,
                    "message": "زیرساخت شبکه مورد نظر اماده نیست",
                    "status": 404
                },status=status.HTTP_404_NOT_FOUND)

            periodicTask = PeriodicTask.objects.filter(name__iexact=f"{blockchain.first().name.lower()}_blockchain_sync_task")
            task_id = f"blockchain_sync_{blockchain.first().name.lower()}"
            if is_active:
                if not periodicTask.exists():
                    return Response({
                        "data": None,
                        "message": "زیرساخت شبکه مورد نظر اماده نیست",
                        "status": 404
                    },status=status.HTTP_404_NOT_FOUND)
                blockchain.update(is_active=True)
                periodicTask.update(enabled=True)
                if not is_task_active(task_id):
                    activate_blockchain_sync(blockchain.first())
                msg = "شبکه مورد نظر فعال شد"
            else:
                blockchain.update(is_active=False)
                if is_task_active(task_id):
                    kill_blockchain_sync_task(blockchain.first())
                if periodicTask.exists():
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
                    task_name = f"{blockchain.name.lower()}_blockchain_sync_task"
                    PeriodicTask.objects.filter(name__iexact=task_name).update(enabled=is_active)
                    if(is_active == 1):
                        activate_blockchain_sync(blockchain)
                    else:
                        kill_blockchain_sync_task(blockchain)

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
