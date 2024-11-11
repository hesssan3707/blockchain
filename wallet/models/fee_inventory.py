from utils.base_model import BaseModel
from django.db import models


class FeeInventory(BaseModel):
    wallet = models.OneToOneField(
        "wallet.Wallet",
        on_delete=models.CASCADE,
        db_index=True,
        null=False,
        unique=True,
    )
    amount = models.FloatField(default=0)

    @classmethod
    def get_or_create_by_wallet_id(cls, wallet_id, defaults=None):
        """
        Get or create a FeeInventory instance based on the provided wallet_id.

        Parameters:
        - wallet_id: The ID of the associated Wallet instance.
        - defaults: Optional dictionary of default values for the FeeInventory instance.

        Returns:
        - FeeInventory instance.
        """
        fee_inventory, created = cls.objects.get_or_create(wallet_id=wallet_id, defaults=defaults)
        return fee_inventory
