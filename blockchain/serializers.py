from rest_framework import serializers

class BlockchainToggleSerializer(serializers.Serializer):
    symbol = serializers.CharField()
    is_active = serializers.BooleanField()

class AllBlockchainsToggleSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()
