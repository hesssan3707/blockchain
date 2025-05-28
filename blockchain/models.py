from django.db import models
from utils.base_model import BaseModel
from django.core.cache import cache


class Blockchain(BaseModel):
    name = models.CharField(null=False, max_length=50, db_index=True)
    bpm = models.IntegerField(null=False , default = 1)
    extra_info = models.JSONField(null=True)

    def __str__(self):
        return self.name

    def get_blockchain_with_name(self, name):
        cache_key = f"blockchain_{name}"
        cached_blockchain = cache.get(cache_key)

        if cached_blockchain is not None:
            return cached_blockchain
        else:
            blockchain = self.objects.filter(name=name).first()

            cache.set(cache_key, blockchain)

            return blockchain
