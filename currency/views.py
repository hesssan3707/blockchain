from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from currency.models import Currency
from blockchain.models import Blockchain
from currency.serializers import RegisterCurrencySerializer,UpdateCurrencySerializer,CurrencySyncListSerializer,CurrencyToggleSerializer


class RegisterCurrencyView(APIView):
    def post(self, request):
        serializer = RegisterCurrencySerializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                "data": None,
                "message": "Validation failed.",
                "status": status.HTTP_400_BAD_REQUEST,
                "errors": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        symbol = data["symbol"]
        blockchain_name = data["blockchain"]

        try:
            blockchain = Blockchain.objects.get(name=blockchain_name)
        except Blockchain.DoesNotExist:
            return Response({
                "data": None,
                "message": "بلاکچین مورد نظر یافت نشد",
                "status": status.HTTP_404_NOT_FOUND
            }, status=status.HTTP_404_NOT_FOUND)

        token_address = data.get("token_address")
        token_abi = data.get("token_abi")

        currency_type = "token" if token_address and token_abi else "coin"

        # بررسی عدم تکرار کوین در یک بلاکچین
        if currency_type == "coin" and Currency.objects.filter(blockchain=blockchain, type="coin").exists():
            return Response({
                "data": None,
                "message": f" روی شبکه '{blockchain_name}' یک ارز به عنوان کوین تعریف شده است ",
                "status": status.HTTP_409_CONFLICT
            }, status=status.HTTP_409_CONFLICT)

        # بررسی تکراری بودن symbol + blockchain
        if Currency.objects.filter(symbol=symbol, blockchain=blockchain).exists():
            return Response({
                "data": None,
                "message": "Currency already exists.",
                "status": status.HTTP_409_CONFLICT
            }, status=status.HTTP_409_CONFLICT)

        currency = Currency.objects.create(
            symbol=symbol,
            blockchain=blockchain,
            type=currency_type,
            token_address=token_address,
            token_abi=token_abi,
            min_withdrawal_amount=data["min_withdrawal_amount"],
            min_balance_collector_amount=data["min_balance_collector_amount"],
        )

        return Response({
            "data": {
                "id": currency.id,
                "symbol": currency.symbol,
                "blockchain": blockchain.name,
                "type": currency.type
            },
            "message": "Currency registered successfully.",
            "status": status.HTTP_201_CREATED
        }, status=status.HTTP_201_CREATED)

class UpdateCurrencyView(APIView):
    def patch(self, request):
        serializer = UpdateCurrencySerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                "data": None,
                "message": "Invalid input.",
                "status": status.HTTP_400_BAD_REQUEST,
                "errors": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        symbol = data["symbol"]
        blockchain_name = data["blockchain"]

        try:
            currency = Currency.objects.get(symbol=symbol, blockchain__name=blockchain_name)
        except Currency.DoesNotExist:
            return Response({
                "data": None,
                "message": "ارز مورد روی شبکه وارد شده یافت نشد",
                "status": status.HTTP_404_NOT_FOUND
            }, status=status.HTTP_404_NOT_FOUND)

        fields_to_update = []

        for field in ["min_withdrawal_amount", "min_balance_collector_amount", "is_active", "token_address", "token_abi"]:
            if field in data:
                setattr(currency, field, data[field])
                fields_to_update.append(field)

        currency.save(update_fields=fields_to_update)

        return Response({
            "data": {"id": currency.id, "symbol": currency.symbol},
            "message": "Currency updated successfully.",
            "status": status.HTTP_200_OK
        }, status=status.HTTP_200_OK)

class CurrencyListView(APIView):
    def get(self, request):
        currencies = Currency.objects.select_related('blockchain').all()
        data = [
            {
                "id": currency.id,
                "symbol": currency.symbol,
                "blockchain": currency.blockchain.name,
                "type": currency.type,
                "is_active": currency.is_active,
                "min_withdrawal_amount": currency.min_withdrawal_amount,
                "min_balance_collector_amount": currency.min_balance_collector_amount,
                "token_address": currency.token_address,
                "token_abi": currency.token_abi
            }
            for currency in currencies
        ]
        return Response({
            "data": data,
            "message": "List of currencies",
            "status": status.HTTP_200_OK
        }, status=status.HTTP_200_OK)

class CurrencyDetailView(APIView):
    def get(self, request, symbol):
        blockchain_name = request.GET.get("blockchain")

        if blockchain_name:
            currency = Currency.objects.filter(
                symbol__iexact=symbol,
                blockchain__name__iexact=blockchain_name
            ).first()

            if not currency:
                return Response({
                    "data": None,
                    "message": "ارز مورد نظر یافت نشد",
                    "status": status.HTTP_404_NOT_FOUND
                }, status=status.HTTP_404_NOT_FOUND)

            data = {
                "id": currency.id,
                "symbol": currency.symbol,
                "blockchain": currency.blockchain.name,
                "type": currency.type,
                "is_active": currency.is_active,
                "min_withdrawal_amount": currency.min_withdrawal_amount,
                "min_balance_collector_amount": currency.min_balance_collector_amount,
                "contract_address": currency.token_address,
                "token_abi": currency.token_abi
            }

            return Response({
                "data": data,
                "message": "Currency retrieved successfully.",
                "status": status.HTTP_200_OK
            }, status=status.HTTP_200_OK)

        else:
            currencies = Currency.objects.filter(symbol__iexact=symbol).select_related("blockchain")

            if not currencies.exists():
                return Response({
                    "data": [],
                    "message": "ارز مورد نظر یافت نشد",
                    "status": status.HTTP_404_NOT_FOUND
                }, status=status.HTTP_404_NOT_FOUND)

            data = [
                {
                    "id": currency.id,
                    "symbol": currency.symbol,
                    "blockchain": currency.blockchain.name,
                    "type": currency.type,
                    "is_active": currency.is_active,
                    "min_withdrawal_amount": currency.min_withdrawal_amount,
                    "min_balance_collector_amount": currency.min_balance_collector_amount,
                    "contract_address": currency.token_address,
                    "token_abi": currency.token_abi
                }
                for currency in currencies
            ]

            return Response({
                "data": data,
                "message": "List of currencies retrieved successfully.",
                "status": status.HTTP_200_OK
            }, status=status.HTTP_200_OK)

class CurrencySyncView(APIView):
    def post(self, request):
        serializer = CurrencySyncListSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                "data": None,
                "message": "Validation failed.",
                "status": 400,
                "errors": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        input_data = serializer.validated_data['currencies']
        # غیرفعال کردن ارزهایی که در لیست ورودی نیستند فقط در بلاکچین مربوطه
        for item in input_data:
            symbol = item['symbol'].upper()
            blockchain_name = item['blockchain']
            try:
                blockchain = Blockchain.objects.get(name=blockchain_name)
            except Blockchain.DoesNotExist:
                continue

            # غیرفعال کردن فقط ارزهایی با همین symbol ولی بلاکچین متفاوت
            Currency.objects.filter(symbol__iexact=symbol).exclude(blockchain=blockchain).update(is_active=False)

        input_keys = []

        for item in input_data:
            symbol = item['symbol'].upper()
            blockchain_name = item['blockchain']
            min_withdrawal = item['min_withdrawal_amount']
            min_balance = item['min_balance_collector_amount']
            token_address = item.get('token_address')
            token_abi = item.get('token_abi')

            try:
                blockchain = Blockchain.objects.get(name=blockchain_name)
            except Blockchain.DoesNotExist:
                continue

            currency_qs = Currency.objects.filter(symbol__iexact=symbol, blockchain=blockchain)
            input_keys.append((symbol, blockchain.id))
            if currency_qs.exists():
                currency = currency_qs.first()
                currency.min_withdrawal_amount = min_withdrawal
                currency.min_balance_collector_amount = min_balance
                currency.is_active = True
                currency.type="token" if token_address and token_abi else "coin"
                currency.token_address=token_address if token_address else None
                currency.token_abi=token_abi if token_abi else None

                currency.save()
            else:
                Currency.objects.create(
                    symbol=symbol,
                    blockchain=blockchain,
                    type="token" if token_address and token_abi else "coin",
                    token_address=token_address if token_address else None,
                    token_abi=token_abi if token_abi else None,
                    min_withdrawal_amount=min_withdrawal,
                    min_balance_collector_amount=min_balance,
                    is_active=True
                )

        return Response({
            "data": None,
            "message": "بروزرسانی اطلاعات ارز ها با موفقیت انجام شد",
            "status": 200
        }, status=status.HTTP_200_OK)


class ToggleCurrencyStatusView(APIView):
    def post(self, request):
        serializer = CurrencyToggleSerializer(data=request.data)
        if serializer.is_valid():
            symbol = serializer.validated_data["symbol"].upper()
            is_active = serializer.validated_data["is_active"]
            delete_if_deactivate = serializer.validated_data["delete_if_deactivate"]

            currencies = Currency.objects.filter(symbol__iexact=symbol)

            if not currencies.exists():
                return Response({
                    "data": None,
                    "message": "ارز مورد نظر یافت نشد",
                    "status": 404
                },status=status.HTTP_404_NOT_FOUND)

            if is_active:
                currencies.update(is_active=True)
                msg = "Currency records activated."
            else:
                if delete_if_deactivate:
                    currencies.delete()
                    msg = "ارز های مورد نظر حذف شدند"
                else:
                    currencies.update(is_active=False)
                    msg = "ارز های مورد نظر غیر فعال شدند"

            return Response({
                "data": None,
                "message": msg,
                "status": 200
            },status=status.HTTP_200_OK)
        return Response({
            "data": None,
            "message": "Validation failed.",
            "status": 400,
            "errors": serializer.errors
        },status=status.HTTP_400_BAD_REQUEST)