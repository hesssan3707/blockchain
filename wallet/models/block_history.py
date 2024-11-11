from utils.base_model import BaseModel
from django.db import models
from user.models.blockchian import Blockchain


class BlockHistory(BaseModel):
    number = models.IntegerField(unique=True)
    blockchain = models.ForeignKey(Blockchain, on_delete=models.CASCADE)

    def __str__(self) -> str:
        return f"{self.number} - {self.blockchain.name}"
