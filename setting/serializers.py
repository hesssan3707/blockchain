from rest_framework import serializers
from setting.models import Setting
import re

class SettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Setting
        fields = ["key", "value"]

    def validate_key(self, value):
        if not value:
            raise serializers.ValidationError("کلید نباید خالی باشد.")
        if not re.match(r'^[a-zA-Z0-9_]+$', value):
            raise serializers.ValidationError("کلید فقط باید شامل حروف، اعداد یا زیرخط (_) باشد.")
        return value

    def validate_key(self, value):
            allowed_keys = ["confirmation_required_amount"]
            if value not in allowed_keys:
                raise serializers.ValidationError("کلید وارد شده معتبر نیست.")
            return value