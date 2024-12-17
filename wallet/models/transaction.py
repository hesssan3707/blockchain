from utils.base_model import BaseModel
from django.db import models
from user.models.currency import Currency
from user.models.user import User
from user.models.blockchian import Blockchain
import hashlib
from provider.nodes.provider_founder_service import ProviderFounderService
import uuid
from django.db.models import F, Sum, Q
from django.db.models.functions import Coalesce

class Transaction(BaseModel):
    TRANSACTION_TYPES = [
        ("withdrawal", "Withdrawal"),
        ("deposit", "Deposit"),
        ("network_fee", "Network_fee"),
        ("balance_collector", "Balance_collector"),
        ("swap_withdrawal", "Swap_Withdrawal"),
        ("swap_deposit", "Swap_Deposit"),
    ]
    STATUS_CHOICES = [
        ("waiting", "Waiting"),
        ("success", "Success"),
        ("failed", "Failed"),
    ]
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, blank=True, null=True)
    transaction_id = models.BigIntegerField(blank=True, null=True)
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE)
    blockchain = models.ForeignKey(Blockchain, on_delete=models.CASCADE)
    wallet = models.ForeignKey(
        "wallet.Wallet", on_delete=models.CASCADE, null=True, blank=True
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    transaction_hash = models.CharField(
        max_length=100, db_index=True, null=True, blank=True
    )
    value = models.FloatField(null=False, blank=False)
    checksum = models.CharField(max_length=32, null=True, blank=True)
    type = models.CharField(max_length=20, choices=TRANSACTION_TYPES, null=False, blank=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, null=False, blank=False)
    external_wallet = models.CharField(max_length=255, null=True)
    memo = models.CharField(max_length=60, null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.type} - {self.status}"

    def calculate_checksum(self):
        checksum_data = f"{str(self.currency_id)}{str(self.blockchain_id)}{str(self.transaction_hash)}{str(self.value)}{str(self.type)}"

        checksum_value = hashlib.md5(checksum_data.encode()).hexdigest()

        return checksum_value

    @staticmethod
    def update_transaction_status(transaction_hash):
        transaction = Transaction.objects.get(transaction_hash=transaction_hash)
        while transaction.status == "waiting":
            status = (
                ProviderFounderService()
                .choose_worthiest_provider(transaction.blockchain)
                .get_transaction_status_with_hash(transaction_hash)
            )
            transaction.status = "success" if status == True else transaction.status
        transaction.save()
        return transaction.status

    @classmethod
    def get_user_balance(cls, user, balance_collector_tr=False):
        from django.db.models import Sum, Case, When, Value, FloatField, F, Q
        from django.db.models.functions import Coalesce

        if not balance_collector_tr:
            balances = (
                cls.objects.filter(user=user, status="success")
                .values(
                    "currency__symbol",
                    "currency__blockchain__name",
                    "wallet__public_key",
                )
                .annotate(
                    balance=Coalesce(
                        Sum(
                            Case(
                                When(type="deposit", then=F("value")),
                                default=Value(0),
                                output_field=FloatField(),
                            )
                        ),
                        0.0,
                    )
                    - Coalesce(
                        Sum(
                            Case(
                                When(type="withdrawal", then=F("value")),
                                default=Value(0),
                                output_field=FloatField(),
                            )
                        ),
                        0.0,
                    ),
                )
                .filter(balance__gt=0)
            )
        else:
            transaction_type_effect = {
                "deposit": 1,
                "withdrawal": -1,
                "network_fee": -1,
                "balance_collector": -1,
            }

            when_conditions = [
                When(type=transaction_type, then=F("value") * effect)
                for transaction_type, effect in transaction_type_effect.items()
            ]

            balances = (
                cls.objects.filter(user=user, status="success", currency__symbol="BTC")
                .values(
                    "currency__symbol",
                    "currency__blockchain__name",
                    "wallet__public_key",
                )
                .annotate(
                    balance=Sum(
                        Case(
                            *when_conditions,
                            default=Value(0),
                            output_field=FloatField(),
                        )
                    )
                )
                .filter(balance__gt=F("currency__min_balance_collector_amount"))
            )

        return balances
