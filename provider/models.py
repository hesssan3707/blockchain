from django.db import models
from utils.base_model import BaseModel


class Provider(BaseModel):
    name = models.CharField(max_length=50, db_index=True)
    free_request = models.IntegerField(default=0)
    today_request = models.IntegerField(default=0)
    fail_limit = models.IntegerField(default=0)
    fail_requests = models.IntegerField(default=0)
    priority = models.IntegerField(default=0)
    url = models.CharField(max_length=100)
    api_key = models.CharField(max_length=255)
    blockchain_name = models.CharField(max_length=50)
    extra_info = models.JSONField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    @property
    def worthy(self):
        if self.is_active:
            remaining = self.free_request - self.today_request
            if remaining > 0:
                return (
                    self.priority * remaining * (self.fail_limit - self.fail_requests)
                )
        return 0

    class Meta:
        verbose_name = "Provider"
        verbose_name_plural = "Providers"
