from rest_framework import serializers
from user.models.user import User  # Replace with the actual model you're using
from user.models.currency import Currency
from user.models.blockchian import Blockchain
from wallet.models import Transaction, Setting


class TransactionRequestSerializer(serializers.Serializer):
    transaction_id = serializers.IntegerField(required=True)
    user_identifier = serializers.CharField(
        error_messages={
            "required": "The user_identifier field is required.",
        },
        required=True,
    )
    amount = serializers.FloatField(
        error_messages={
            "required": "The amount field is required.",
        },
        required=True,
    )
    blockchain_name = serializers.CharField(
        error_messages={
            "required": "The blockchain_name field is required.",
        },
        required=True,
    )
    wallet_address = serializers.CharField(
        error_messages={
            "required": "The wallet_address field is required.",
        },
        required=True,
    )
    currency_symbol = serializers.CharField(
        error_messages={
            "required": "The currency_symbol field is required.",
        },
        required=True,
    )
    agreed_fee = serializers.FloatField(
        error_messages={
            "required": "The agreed_fee field is required.",
        },
        required=True,
    )
    memo = serializers.IntegerField(required=False)

    def validate_user_identifier(self, value):
        if value is None or not User.objects.filter(identifier=value).exists():
            raise serializers.ValidationError(
                "User identifier does not exist in the database."
            )
        return value

    def validate_currency_symbol(self, value):
        if value is None or not Currency.objects.filter(symbol=value).exists():
            raise serializers.ValidationError(
                "Currency_symbol does not exist in the database."
            )
        return value

    def validate_blockchain_name(self, value):
        if value is None or not Blockchain.objects.filter(name=value).exists():
            raise serializers.ValidationError(
                "Blockchain does not exist in the database."
            )
        return value

    def validate_transaction_id(self, value):
        if Transaction.objects.filter(transaction_id=value).exists():
            raise serializers.ValidationError(
                "A transaction with this transaction_id already exists."
            )
        return value

    def __call__(self, *args, **kwargs):
        self.validate_user_identifier(self.initial_data.get("user_identifier"))
        self.validate_currency_symbol(self.initial_data.get("currency_symbol"))
        self.validate_blockchain_name(self.initial_data.get("blockchain_name"))
        self.validate_transaction_id(self.initial_data.get("transaction_id"))


class TransactionSerializer(serializers.ModelSerializer):
    currency_name = serializers.SerializerMethodField()
    blockchain_name = serializers.SerializerMethodField()
    created_at_timestamp = serializers.SerializerMethodField()


    class Meta:
        model = Transaction
        fields = [
            "created_at",
            "created_at_timestamp",
            "transaction_hash",
            "value",
            "type",
            "status",
            "external_wallet",
            "currency_id",
            "currency_name",
            "blockchain_id",
            "blockchain_name",
            "transaction_id",
            "description",
        ]

    def get_currency_name(self, obj):
        return obj.currency.symbol if obj.currency else None

    def get_blockchain_name(self, obj):
        return obj.blockchain.name if obj.blockchain else None

    def get_created_at_timestamp(self, obj):
        if obj.created_at:
            return int(obj.created_at.timestamp())
        return None


class SwapSerializer(serializers.Serializer):
    user_identifier = serializers.CharField(required=True)
    amount = serializers.FloatField(required=True)
    blockchain_name = serializers.CharField(required=True)
    currency_source = serializers.CharField(required=True)
    currency_dest = serializers.CharField(required=True)

    def validate_user_identifier(self, value):
        if value is None or not User.objects.filter(identifier=value).exists():
            raise serializers.ValidationError(
                "User identifier does not exist in the database."
            )
        return value

    def validate_currency_symbol(self, value):
        if value is None or not Currency.objects.filter(symbol=value).exists():
            raise serializers.ValidationError(
                "Currency_symbol does not exist in the database."
            )
        return value

    def validate_blockchain_name(self, value):
        if value is None or not Blockchain.objects.filter(name=value).exists():
            raise serializers.ValidationError(
                "Blockchain does not exist in the database."
            )
        return value

    def __call__(self, *args, **kwargs):
        self.validate_user_identifier(self.initial_data.get("user_identifier"))
        self.validate_currency_symbol(self.initial_data.get("currency_symbol"))
        self.validate_blockchain_name(self.initial_data.get("blockchain_name"))


class SettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Setting
        fields = ["key", "value"]
