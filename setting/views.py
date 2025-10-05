from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Setting

from setting.serializers import SettingSerializer

class UpdateSettingView(APIView):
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
                "message": "Error happened!",
                "status": status.HTTP_400_BAD_REQUEST,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
