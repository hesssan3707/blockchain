from django.db import models
from utils.base_model import BaseModel
from django.db.models import Sum, F, ExpressionWrapper, fields
from django.db import models
from django.db.models import F, OuterRef, Subquery, Window
from django.db.models.functions import RowNumber
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)


class CustomUserManager(BaseUserManager):
    def create_user(self, identifier, priority, password=None, **extra_fields):
        if not identifier:
            raise ValueError("The identifier field must be set")
        user = self.model(identifier=identifier, priority=priority, **extra_fields)
        if password:
            user.set_password(password)

        user.save(using=self._db)
        return user

    def create_superuser(self, identifier, priority, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(identifier, priority, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    identifier = models.CharField(max_length=128, unique=True)

    priority = models.IntegerField(choices=[(1, '1'), (2, '2'), (3, '3'), (4, '4')], default=4)

    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    objects = CustomUserManager()

    USERNAME_FIELD = "identifier"
    REQUIRED_FIELDS = ["priority"]

    @classmethod
    def get_ranked_results(cls):
        subquery = cls.objects.filter(
            wallet__user__priority__gte=12,
            wallet__blockchain__id=OuterRef('blockchain_id'),
            wallet__user=OuterRef('wallet__user_id'),
            wallet__currency_information__blockchain=OuterRef('blockchain_id')
        ).annotate(
            currency_priority=F('wallet__user__priority') * F('wallet__currency_information__priority'),
            row_num=Window(
                expression=RowNumber(),
                partition_by=F('wallet__currency_information__currency_id'),
                order_by=[F('currency_priority').desc()]
            )
        ).values(
            'wallet__user__identifier',
            'wallet__user__priority',
            'wallet__currency_information__blockchain_id',
            'wallet__id',
            'currency_priority',
            'wallet__currency_information__currency_id',
            'wallet__currency_information__token_abi',
            'wallet__currency_information__token_address'
        ).filter(row_num=1)

        ranked_results = cls.objects.filter(
            id__in=Subquery(subquery.values('id'))
        )

        return ranked_results

    @classmethod
    def get_users_with_currency_information(cls):
        # Annotate the User queryset with the sum of user_priority * currency_information
        users_with_product = cls.objects.annotate(
            total_priority_product=ExpressionWrapper(
                F('priority') * Sum('wallet__currencyinformation__priority'),
                output_field=fields.FloatField()
            )
        )

        # Filter users based on the condition user_priority * currency_information >= 12
        filtered_users = users_with_product.filter(total_priority_product__gte=12)

        # Prefetch related data to reduce database queries
        filtered_users = filtered_users.prefetch_related(
            'wallet_set__currencyinformation_set'
        )

        # Retrieve the actual users from the queryset
        users_with_currency_info = list(filtered_users)

        return users_with_currency_info

    def __str__(self):
        return f"{self.identifier} - Priority: {self.priority}"
