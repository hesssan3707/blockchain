from celery import shared_task
from wallet.models.wallet import Wallet


@shared_task(rate_limit="5/s")
def sync_user_wallet_balances(transaction_data):
    return Wallet.update_wallet_balance_with_data(transaction_data)
