from celery import shared_task, group
from django.db import transaction
from user.models.currency import Currency
from user.models.user import User
from provider.nodes.provider_founder_service import ProviderFounderService
from wallet.models.wallet import Wallet
from wallet.models.wallet_balance import WalletBalance
from decimal import Decimal
from django.db.models import F
import time
from etebareshahr_dapp.celery import app


@shared_task(rate_limit="5/s")
def update_high_priority_user_balance():
    tasks = [
        update_priority_user_balance.s(16, 12, "BSC"),
        update_priority_user_balance.s(16, 12, "ETH"),
        update_priority_user_balance.s(16, 12, "TRON"),
    ]
    group(*tasks).apply_async()


@shared_task(rate_limit="5/s")
def update_medium_priority_user_balance():
    tasks = [
        update_priority_user_balance.s(9, 8, "BSC"),
        update_priority_user_balance.s(9, 8, "ETH"),
        update_priority_user_balance.s(9, 8, "TRON"),
    ]
    group(*tasks).apply_async()


@shared_task(rate_limit="5/s")
def update_low_priority_user_balance():
    tasks = [
        update_priority_user_balance.s(6, 3, "BSC"),
        update_priority_user_balance.s(6, 3, "ETH"),
        update_priority_user_balance.s(6, 3, "TRON"),
    ]
    group(*tasks).apply_async()


@shared_task(rate_limit="5/s")
def update_no_priority_user_balance():
    tasks = [
        update_priority_user_balance.s(2, 1, "BSC"),
        update_priority_user_balance.s(2, 1, "ETH"),
        update_priority_user_balance.s(2, 1, "TRON"),
    ]
    group(*tasks).apply_async()


@shared_task(rate_limit="5/s")
def update_priority_user_balance(
    highest_priority: int, lowest_priority: int, blockchain_name: str
):
    # users = User.objects.filter(priority__gt=lowest_priority, priority__lte=highest_priority)
    users = User.objects.all()
    tasks = []
    for user in users:
        wallets = Wallet.objects.filter(
            user_id=user.id, blockchain__name=blockchain_name, is_active=True
        )
        currency_ids = Currency.objects.filter(
            blockchain__name=blockchain_name,
            priority__gte=lowest_priority,
            priority__lte=highest_priority,
        ).values_list("id", flat=True)
        task_group = []
        for wallet in wallets:
            task_group.extend(
                [
                    get_balance_of_specific_wallet_task.s(
                        currency_id, wallet.id, blockchain_name
                    )
                    for currency_id in currency_ids
                ]
            )
        tasks.append(group(*task_group))

    group(*tasks).apply_async()


@shared_task(rate_limit="5/s")
def get_balance_of_specific_wallet_task(currency_id, wallet_id, blockchain_name):
    currency = Currency.objects.get(id=currency_id)
    wallet = Wallet.objects.get(id=wallet_id)

    token_address = currency.token_address
    currency_type = currency.type

    provider_service = ProviderFounderService().choose_worthiest_provider(
        blockchain_name
    )

    if currency_type == "token":
        token_balance = provider_service.get_token_balance(wallet.public_key, currency)
        update_or_create_wallet_balance.apply_async(
            args=[currency_id, wallet_id, token_balance]
        )
    elif currency_type == "coin":
        coin_balance = provider_service.get_coin_balance(wallet.public_key)
        update_or_create_wallet_balance.apply_async(
            args=[currency_id, wallet_id, coin_balance]
        )


@shared_task(rate_limit="5/s")
def update_or_create_wallet_balance(currency_id, wallet_id, network_balance):
    currency_information = Currency.objects.get(id=currency_id)
    wallet = Wallet.objects.get(id=wallet_id)

    with transaction.atomic():
        wallet_balance, created = WalletBalance.objects.get_or_create(
            currency=currency_information,
            wallet=wallet,
            defaults={
                "network_balance": network_balance,
                "user_balance": network_balance,
            },
        )

        if not created:
            try:
                wallet_balance.network_balance = network_balance
                different_balance = network_balance - wallet_balance.user_balance

                if different_balance > Decimal("0"):
                    wallet_balance.user_balance = F("user_balance") + different_balance
                wallet_balance.save()
            except Exception as e:
                print(e)
