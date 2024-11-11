from wallet.tasks import process_safe_wallet_fee
from celery import shared_task, group
from etebareshahr_dapp.celery import app


@shared_task(rate_limit="5/s")
def transfer_bsc_network_fee():
    return process_safe_wallet_fee("BSC")


@shared_task(rate_limit="5/s")
def transfer_eth_network_fee():
    process_safe_wallet_fee("ETH")


@shared_task(rate_limit="5/s")
def transfer_tron_network_fee():
    process_safe_wallet_fee("TRON")
