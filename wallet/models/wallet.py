from user.models.user import User
from utils.base_model import BaseModel
from django.db import models
from user.models.blockchian import Blockchain
from provider.nodes.provider_founder_service import ProviderFounderService
from django.apps import apps
from provider.wallet_generator.wallet_generator_factory import (
    WalletGeneratorFactory,
)

class Wallet(BaseModel):
    user = models.ForeignKey(User, on_delete=models.PROTECT, null=False, db_index=True)
    blockchain = models.ForeignKey(Blockchain, on_delete=models.PROTECT, null=False, db_index=True)
    public_key = models.CharField(max_length=255, null=False, db_index=True)
    private_key = models.CharField(max_length=255, db_index=True, null=True, blank=True)
    mnemonic = models.CharField(max_length=255, null=True, blank=True)
    memo = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    admin_wallet = models.BooleanField(default=False)
    exchange_wallet = models.BooleanField(default=False)
    description = models.TextField(null=True, blank=True)

    class Meta:
        unique_together = [["user", "blockchain"]]

    def __str__(self) -> str:
        return f"{self.user.identifier} - {self.public_key}"

    @classmethod
    def get_or_create_wallet(cls, blockchain_name, user_identifier):
        try:
            user = User.objects.get(identifier=user_identifier)
        except Exception:
            return None
        try:
            wallet = cls.objects.get(
                user=user, blockchain__name=blockchain_name, is_active=1
            )
        except cls.DoesNotExist:
            wallet = (
                WalletGeneratorFactory()
                .create_wallet_generator_service(blockchain_name)
                .generate_wallet(user)
            )
        return wallet

    @staticmethod
    def update_wallet_balance_with_data(transaction_data):
        WalletBalance = apps.get_model(app_label="wallet", model_name="WalletBalance")
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        wallet_balance_id = transaction_data.get("wallet_balance_id")

        wallet_balance = WalletBalance.objects.get(id=wallet_balance_id)

        transaction_status = Transaction.update_transaction_status(
            transaction_data.get("transaction_hash")
        )

        if transaction_status == "success":
            try:
                Wallet.update_wallet_balance(wallet_balance)
            except Exception:
                raise Exception("Failed to process transaction fee")
        else:
            print("Transaction failed")
            try:
                raise Exception("Transaction failed")
            except Exception:
                raise Exception("Failed to process transaction failure")

    @staticmethod
    def update_wallet_balance(wallet_balance):
        if wallet_balance.currency.is_token:
            new_amount = (
                ProviderFounderService()
                .choose_worthiest_provider(wallet_balance.wallet.blockchain.name)
                .get_token_balance(
                    wallet_balance.wallet.public_key, wallet_balance.currency
                )
            )
        else:
            new_amount = (
                ProviderFounderService()
                .choose_worthiest_provider(wallet_balance.wallet.blockchain.name)
                .get_coin_balance(wallet_balance.wallet.public_key)
            )
        wallet_balance.network_balance = new_amount
        wallet_balance.save()
        wallet_balance.refresh_from_db()
