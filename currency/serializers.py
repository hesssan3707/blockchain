from rest_framework import serializers
from currency.models import Currency
from blockchain.models import Blockchain


class RegisterCurrencySerializer(serializers.Serializer):
    symbol = serializers.CharField()
    blockchain = serializers.CharField()
    token_address = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    token_abi = serializers.JSONField(required=False, allow_null=True)
    min_withdrawal_amount = serializers.FloatField()
    min_balance_collector_amount = serializers.FloatField()

    def validate(self, data):
        token_address = data.get("token_address")
        token_abi = data.get("token_abi")

        # اگر یکی از این دو بود، هردو باید باشند
        if (token_address and not token_abi) or (token_abi and not token_address):
            raise serializers.ValidationError("Both token_address and token_abi must be provided together.")

        return data


class UpdateCurrencySerializer(serializers.Serializer):
    symbol = serializers.CharField(max_length=255)
    blockchain = serializers.CharField(max_length=255)
    min_withdrawal_amount = serializers.FloatField(required=False)
    min_balance_collector_amount = serializers.FloatField(required=False)
    is_active = serializers.BooleanField(required=False)
    token_address = serializers.CharField(max_length=255, required=False, allow_blank=True, allow_null=True)
    token_abi = serializers.JSONField(required=False, allow_null=True)

    def validate_symbol(self, value):
        return value.upper()

    def validate_token_address(self, value):
        if value is not None and value.strip() == "":
            raise serializers.ValidationError("Token address cannot be only whitespace.")
        return value

    def validate(self, data):
        symbol = data.get("symbol")
        blockchain_name = data.get("blockchain")
        token_address = data.get("token_address")

        if token_address:
            # بررسی اینکه این توکن آدرس قبلاً در جای دیگری ثبت نشده باشد
            existing_qs = Currency.objects.filter(token_address=token_address).exclude(
                symbol__iexact=symbol, blockchain__name__iexact=blockchain_name
            )
            if existing_qs.exists():
                raise serializers.ValidationError({
                    "token_address": "Token address already exists for another currency."
                })

        return data

class CurrencySyncItemSerializer(serializers.Serializer):
    symbol = serializers.CharField()
    blockchain = serializers.CharField()
    min_withdrawal_amount = serializers.FloatField()
    min_balance_collector_amount = serializers.FloatField()
    token_address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    token_abi = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    def validate(self, data):
        token_address = data.get('token_address')
        token_abi = data.get('token_abi')

        if token_address or token_abi:
            if not token_address or not token_abi:
                raise serializers.ValidationError("Both token_address and token_abi must be provided together.")

        return data


class CurrencySyncListSerializer(serializers.Serializer):
    currencies = CurrencySyncItemSerializer(many=True)

    def validate(self, data):
        seen_addresses = set()
        for item in data['currencies']:
            token_address = item.get('token_address')
            if token_address:
                if token_address in seen_addresses:
                    raise serializers.ValidationError(f"Duplicate token_address found: {token_address}")
                seen_addresses.add(token_address)
        return data


class CurrencyToggleSerializer(serializers.Serializer):
    symbol = serializers.CharField()
    is_active = serializers.BooleanField()
    delete_if_deactivate = serializers.BooleanField(required=False, default=False)
