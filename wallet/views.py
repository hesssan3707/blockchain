from rest_framework.views import APIView, status
from rest_framework.response import Response
from user.models.user import User
from wallet.models.wallet_balance import WalletBalance
from wallet.models.wallet import Wallet
from django.shortcuts import get_object_or_404
from wallet.serializers import (
    TransactionRequestSerializer,
    TransactionSerializer,
    SwapSerializer,
    SettingSerializer,
)
from wallet.tasks import withdrawal, swap
from wallet.models import Transaction, Setting
from user.models.blockchian import Blockchain
from provider.exchanges.nobitex import Nobitex
from datetime import datetime
class WalletAddressView(APIView):

    def get(self, request):
        wallet = Wallet.get_or_create_wallet(
            request.GET.get("blockchain_name"), request.GET.get("user_identifier")
        )
        if wallet:
            return Response(
                {
                    "data": {
                        "address": wallet.public_key,
                        "memo": wallet.memo,
                        "blockchain_name": wallet.blockchain.name,
                    },
                    "message": "Wallet retrieved/created successfully",
                    "status": 200,
                },
                status=status.HTTP_200_OK,
            )
        return Response(
            {
                "data": None,
                "message": "User or Blackchain Not Found",
                "status": 404,
            },
            status=status.HTTP_404_NOT_FOUND,
        )


class BalanceView(APIView):

    def get(self, request):
        blockchain_name = request.GET.get("blockchain_name")
        user_identifier = request.GET.get("user_identifier")

        if user_identifier is None:
            return Response(
                {
                    "data": None,
                    "message": "user_identifier query param is required",
                    "status": 400,
                },
                status=400,
            )
        try:
            user = User.objects.get(identifier=user_identifier)
        except:
            return Response(
                {"data": None, "message": "User not found", "status": 404}, status=404
            )

        if blockchain_name:
            user_assets = {}

            wallet = get_object_or_404(
                Wallet, user=user, blockchain__name=blockchain_name
            )
            wallet_balances = WalletBalance.objects.filter(wallet=wallet)

            user_assets = {
                "blockchain_name": wallet.blockchain.name,
                "wallet_address": wallet.public_key,
                "assets": [],
            }

            for wallet_balance in wallet_balances:
                user_assets["assets"].append(
                    {
                        "currency_symbol": wallet_balance.currency.symbol,
                        "value": wallet_balance.user_balance,
                    }
                )
        else:
            user_assets = []
            wallets = Wallet.objects.filter(user=user)

            for wallet in wallets:
                wallet_balances = WalletBalance.objects.filter(wallet=wallet)

                user_assets.append(
                    {
                        "blockchain_name": wallet.blockchain.name,
                        "wallet_address": wallet.public_key,
                        "assets": [],  # Initialize assets list
                    }
                )

                for wallet_balance in wallet_balances:
                    user_assets[-1]["assets"].append(
                        {
                            "currency_symbol": wallet_balance.currency.symbol,
                            "value": wallet_balance.user_balance,
                        }
                    )

        return Response({"data": user_assets, "message": "", "status": 200}, status=200)


class TransactionView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = TransactionRequestSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        # if data["blockchain_name"] != "BSC":
        #     Nobitex.withdrawal(
        #         data["wallet_address"],
        #         data["amount"],
        #         data["blockchain_name"],
        #         data["currency_symbol"],
        #         data["user_identifier"],
        #         data["agreed_fee"],
        #     )
        # else:
        tx_id = withdrawal(
            int(data["transaction_id"]),
            data["wallet_address"],
            data["amount"],
            data["blockchain_name"],
            data["currency_symbol"],
            data["user_identifier"],
            data["agreed_fee"],
            data.get("memo", None),
        )

        return self.success_response(
            f"{tx_id}",
            "Created Successfully",
            status.HTTP_200_OK,
        )

    def get(self, request):
        ids = request.GET.getlist("ids")

        if not ids:
            return self.error_response("No valid ids provided")
        transactions = Transaction.objects.filter(transaction_id__in=ids)

        if not transactions.exists():
            return self.error_response("No transactions found for the provided IDs")

        serializer = TransactionSerializer(transactions, many=True)
        return Response(
            {
                "data": serializer.data,
                "message": "User transactions retrieved successfully",
                "status": 200,
            },
            status=status.HTTP_200_OK,
        )

    def error_response(self, message, status_code=status.HTTP_400_BAD_REQUEST):
        return Response(
            {
                "data": None,
                "message": message,
                "status": status_code,
            },
            status=status_code,
        )

    def success_response(self, data=None, message=None, status_code=status.HTTP_200_OK):
        return Response(
            {
                "data": data,
                "message": message,
                "status": status_code,
            },
            status=status_code,
        )

    def user_not_found_response(self):
        return self.error_response("User not found", status.HTTP_404_NOT_FOUND)


class TransactionListView(APIView):
    def get(self, request):
        user_identifier = request.GET.get("user_identifier")
        blockchain_name = request.GET.get("blockchain_name")
        transaction_type = request.GET.get("type")
        from_date = request.GET.get("from_date")  # Timestamp


        if not user_identifier:
            return self.error_response("User identifier required")

        try:
            user = User.objects.prefetch_related("wallet_set").get(
                identifier=user_identifier
            )
        except User.DoesNotExist:
            return self.user_not_found_response()
        user_transactions = Transaction.objects.filter(user=user)
        if blockchain_name:
            user_transactions = user_transactions.filter(
                blockchain__name=blockchain_name
            )
        if transaction_type:
            user_transactions = user_transactions.filter(type=transaction_type)

        if from_date:
            try:
                from_date_datetime = datetime.fromtimestamp(int(from_date))
                user_transactions = user_transactions.filter(
                    created_at__gte=from_date_datetime
                )
            except ValueError:
                return self.error_response("Invalid from_date format")

        serializer = TransactionSerializer(user_transactions, many=True)
        return Response(
            {
                "data": serializer.data,
                "message": "User transactions retrieved successfully",
                "status": 200,
            },
            status=status.HTTP_200_OK,
        )

    def error_response(self, message, status_code=status.HTTP_400_BAD_REQUEST):
        return Response(
            {
                "data": None,
                "message": message,
                "status": status_code,
            },
            status=status_code,
        )

    def success_response(self, message, status_code):
        return Response(
            {
                "data": None,
                "message": message,
                "status": status_code,
            },
            status=status_code,
        )

    def user_not_found_response(self):
        return self.error_response("User not found", status.HTTP_404_NOT_FOUND)


class SwapView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = SwapSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        tx_id = swap(
            data["user_identifier"],
            data["amount"],
            data["blockchain_name"],
            data["currency_source"],
            data["currency_dest"],
        )

        return Response(
            {
                "data": None,
                "message": tx_id,
                "status": "True",
            },
            status=status.HTTP_200_OK,
        )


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
                "message": serializer.errors,
                "status": status.HTTP_400_BAD_REQUEST,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
