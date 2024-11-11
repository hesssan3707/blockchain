from utils.base_model import BaseModel
from django.db import models
from user.models.currency import Currency
from user.models.blockchian import Blockchain
from user.models.user import User


class Income(BaseModel):
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, db_index=True, null=False)
    blockchain = models.ForeignKey(Blockchain, on_delete=models.CASCADE, null=False, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=False, db_index=True)
    amount = models.FloatField(default=0)

    TYPE_CHOICES = [
        ('surcharge_fee', 'Surcharge Fee'),
        ('pledge_fee', 'Pledge Fee'),
    ]

    type = models.CharField(max_length=15, choices=TYPE_CHOICES)
