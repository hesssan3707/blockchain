import abc
from abc import ABC
from provider.models import Provider
from typing import Union
from provider.enums import ProviderNames
from user.models.currency import Currency
from django.apps import apps
import requests
from user.models.blockchian import Blockchain
from web3 import Web3
from utils.response import SuccessResponse, ErrorResponse
from django.db.models import Sum, F, FloatField, ExpressionWrapper, Q, Case, When, Value

class ProviderBaseService(ABC):

    def __init__(self):
        self.provider = Provider
        self.provider_names = ProviderNames
        self.currency = Currency()

    @abc.abstractmethod
    def get_base_url(self):
        pass

    def swap_currency(
        self, user_identifier, amount, blockchain_name, currency_source, currency_dest
    ):
        pass

    @abc.abstractmethod
    def get_api_key(self):
        pass

    @abc.abstractmethod
    def create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol=None,
        tx_type="withdrawal",
    ):
        pass

    @abc.abstractmethod
    def create_transaction_with_private_key(
        self,
        sender_address,
        sender_private_key,
        recipient_address,
        amount,
        token_symbol="BNB",
        tx_type="withdrawal",
    ):
        pass

    @abc.abstractmethod
    def get_transaction_detail_with_transaction_hash(self, transaction_hash):
        pass

    @abc.abstractmethod
    def get_transaction_fee_with_transaction_hash(self, transaction_hash):
        pass

    @abc.abstractmethod
    def health_check(self):
        pass

    @abc.abstractmethod
    def broadcast_transaction(self, signed_transaction):
        pass

    @abc.abstractmethod
    def create_wallet(self):
        pass

    def get_balance(self, user, currency):
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        transactions = Transaction.objects.filter(
            user=user,
            currency=currency,
            status="success",
        )

        # Use aggregate to calculate the balance
        balance_data = transactions.aggregate(
            balance=Sum(
                Case(
                    # Add value for deposit and balance_collector transactions
                    When(type="deposit", then=F("value")),
                    # Subtract value for withdrawal and network_fee transactions
                    When(
                        type="withdrawal",
                        then=ExpressionWrapper(-F("value"), output_field=FloatField()),
                    ),
                    default=Value(0),
                    output_field=FloatField(),
                )
            )
        )

        # Retrieve the balance from the aggregate result, defaulting to 0.0 if None
        balance = balance_data["balance"] or 0.0
        return balance

    @abc.abstractmethod
    def get_transaction_status_with_hash(self, transaction_hash: str):
        pass

    @abc.abstractmethod
    def get_fee_price_in_network_coin(self):
        pass

    def get_provider_by_name(self, provider_name: str) -> Union[Provider, None]:
        try:
            return self.provider.objects.get(name=provider_name)
        except Provider.DoesNotExist:
            return None

    def get_provider_with_id(self, provider_id: int) -> Union[Provider, None]:
        try:
            return self.provider.objects.get(id=provider_id)
        except Provider.DoesNotExist:
            return None

    def get_wallet_with_public_key(self, public_key: str, blockchain_name: str):
        try:
            print("*")
            print(public_key)
            print(blockchain_name)
            Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
            return Wallet.objects.get(
            public_key=public_key, blockchain__name=blockchain_name
        )
        except Exception:
            raise ErrorResponse("Sender Wallet Not Found")

    def get_currency_with_symbol(self, symbol, blockchain_name):
        try:
            return Currency.objects.get(symbol=symbol, blockchain__name=blockchain_name)
        except Exception as e:
            raise ErrorResponse(str(e))

    def store_transaction(
        self,
        currency_symbol,
        blockchain_name,
        wallet_address,
        transaction_hash,
        value,
        transaction_type,
        external_wallet=None,
        status="waiting",
    ):
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        currency = Currency.objects.get(symbol=currency_symbol)
        blockchain = Blockchain.objects.get(name=blockchain_name)
        wallet = Wallet.objects.get(public_key=wallet_address, blockchain=blockchain)
        Transaction.objects.create(
            currency=currency,
            blockchain=blockchain,
            wallet=wallet,
            user=wallet.user,
            transaction_hash=transaction_hash,
            value=value,
            type=transaction_type,
            checksum=Transaction().calculate_checksum(),
            status=status,
            external_wallet=external_wallet,
        )
