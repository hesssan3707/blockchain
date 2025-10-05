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
            raise serializers.ValidationError("ادرس توکن و abi توکن باید باهم پرشده باشند")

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
            raise serializers.ValidationError("ادرس توکن وارد شده معتبر نیست")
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
                    "token_address": "در حال حاضر ارز دیجیتالی با این ادرس توکن ثبت شده است"
                })

        return data

class CurrencySyncItemSerializer(serializers.Serializer):
    symbol = serializers.CharField()
    blockchain = serializers.CharField()
    min_withdrawal_amount = serializers.FloatField()
    min_balance_collector_amount = serializers.FloatField()
    token_address = serializers.CharField(required=False, allow_null=True, allow_blank=True , max_length=500)
    token_abi = serializers.JSONField(required=False, allow_null=True)

    def validate(self, data):
        token_address = data.get('token_address')
        token_abi = data.get('token_abi')

        if token_address or token_abi:
            if not token_address or not token_abi:
                raise serializers.ValidationError("ادرس توکن و abi توکن باید باهم پرشده باشند")
            if len(token_abi) > 100:
                raise serializers.ValidationError("تعداد توابع داخل token_abi نباید بیشتر از 100 تا باشد.")

        return data


class CurrencySyncListSerializer(serializers.Serializer):
    currencies = CurrencySyncItemSerializer(many=True)

    def validate(self, data):
        seen_addresses = set()
        seen_coin_blockchains = set()

        for item in data['currencies']:
            token_address = item.get('token_address')
            token_abi = item.get('token_abi')
            blockchain_name = item.get('blockchain')
            symbol = item.get('symbol').upper()

            # Check for duplicate token_address
            if token_address:
                if token_address in seen_addresses:
                    raise serializers.ValidationError(f"توکن ادرس {token_address} دو بار وارد شده است .توکن ادرس باید یکتا باشد")
                seen_addresses.add(token_address)

            # If both are empty => it's a Coin
            if not token_address and not token_abi:
                if blockchain_name in seen_coin_blockchains:
                    raise serializers.ValidationError(f"روی هر شبکه فقط یک کوین میتواند ثبت شود")
                seen_coin_blockchains.add(blockchain_name)

                # Check DB for existing coin for this blockchain with a different symbol
                from currency.models import Currency
                existing_coin = Currency.objects.filter(
                    blockchain__name=blockchain_name,
                    type='coin',
                    is_active=1
                ).exclude(symbol__iexact=symbol).first()
                if existing_coin:
                    raise serializers.ValidationError(
                        f" روی شبکه '{blockchain_name}' یک ارز از نوع کوین ثبت شده است . هر شبکه یک کوین میتواند داشته باشد "
                    )

        return data



class CurrencyToggleSerializer(serializers.Serializer):
    symbol = serializers.CharField()
    is_active = serializers.BooleanField()
    delete_if_deactivate = serializers.BooleanField(required=False, default=False)

    def validate(self, data):
        symbol = data.get('symbol')
        is_active = data.get('is_active')
        delete_permanent = data.get('delete_permanent', False)
        if is_active:
            # گرفتن تمام رکوردهایی با این symbol (در همه بلاکچین‌ها)
            currencies = Currency.objects.filter(symbol__iexact=symbol)

            for currency in currencies:
                # فقط اگر رکورد قراره فعال بشه و از نوع coin هست (یعنی آدرس و abi نداره)
                if currency.type == 'coin':
                    # چک کن ببین آیا تو همون بلاکچین، کوین فعال دیگه‌ای وجود داره
                    coin_exists = Currency.objects.filter(
                        blockchain=currency.blockchain,
                        type='coin',
                        is_active=True
                    ).exclude(id=currency.id).exists()

                    if coin_exists:
                        raise serializers.ValidationError(
                            f" روی شبکه '{currency.blockchain.name}' در حال حاظر یک ارز از نوع کوین تعریف شده است.امکان ثبت کوین جدید روی این شبکه وجود ندارد "
                        )

        return data
