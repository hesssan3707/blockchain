from django.db import models
from utils.base_model import BaseModel
from django.core.cache import cache


class Currency(BaseModel):

    CURRENCY_TYPE_CHOICES = [
        ("token", "Token"),
        ("coin", "Coin"),
    ]

    symbol = models.CharField(max_length=255, db_index=True)
    blockchain = models.ForeignKey(
        "blockchain.Blockchain", on_delete=models.PROTECT, db_index=True, related_name="blockchain"
    )
    type = models.CharField(max_length=5, choices=CURRENCY_TYPE_CHOICES)
    token_address = models.CharField(
        max_length=255, null=True, blank=True, db_index=True
    )
    token_abi = models.JSONField(null=True, blank=True)
    priority = models.IntegerField(
        choices=[(1, "1"), (2, "2"), (3, "3"), (4, "4")], default=1
    )
    min_withdrawal_amount = models.FloatField(default=0)
    min_balance_collector_amount = models.FloatField(default=0)

    def __str__(self):
        return f"{self.symbol} - {self.blockchain.name}"


    def get_all_currencies_with_info_by_blockchain(self, blockchain_name):
        """
        Get all currencies with information for a specific blockchain.

        Args:
            blockchain_name (str): The name of the blockchain.

        Returns:
            list: List of dictionaries containing currency details and information.
        """
        cache_key = f'currencies:{blockchain_name}'

        cached_data = cache.get(cache_key)

        if cached_data:
            return cached_data

        currencies_info = (
            Currency.objects.filter(blockchain__name=blockchain_name)
            .select_related("blockchain")
            .values(
                currency_symbol=models.F("symbol"),
                currency_id=models.F("id"),
                blockchain_name=models.F("blockchain__name"),
                type=models.F("type"),
                token_address=models.F("token_address"),
                token_abi=models.F("token_abi"),
            )
        )

        currencies_info_list = list(currencies_info)

        if currencies_info_list:
            cache.set(cache_key, currencies_info_list, timeout=1)

        return currencies_info_list

    @property
    def is_token(self):
        if self.type == "token":
            return True
        return False

    def save(self, *args, **kwargs):
            if self.symbol:
                self.symbol = self.symbol.upper()
            super().save(*args, **kwargs)
