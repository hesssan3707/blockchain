from rest_framework import serializers


class UserRequestSerializer(serializers.Serializer):
    user_identifier = serializers.CharField(
        error_messages={
            "required": "The user_identifier field is required.",
        },
        required=True,
    )
