from __future__ import absolute_import, unicode_literals
import os
from django.conf import settings
from django import setup

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'etebareshahr_dapp.settings')

from celery import Celery
from celery.schedules import crontab

setup()

app = Celery('etebareshahr_dapp')
app.conf.enable_utc = False
app.config_from_object(settings, namespace='CELERY')

app.autodiscover_tasks(
    [
        "wallet.tasks.withdrawal_service",
        "provider.tasks.sch_provider_availability",
        "provider.tasks.sch_check_wallet_balance",
        "provider.tasks.sch_safe_wallet_transfer",
        "provider.tasks.check_block_data",
        "provider.tasks.direct_transaction",
    ],
    force=True,
)

app.conf.beat_schedule = {
    # "eth_safe_wallet_transfer": {
    #     "task": "provider.tasks.sch_safe_wallet_transfer.transfer_ethereum",
    #     "schedule": crontab(minute="*/5"),
    # },
    # "tron_safe_wallet_transfer": {
    #     "task": "provider.tasks.sch_safe_wallet_transfer.transfer_tron",
    #     "schedule": crontab(minute="*/5"),
    # },
    # "bsc_safe_wallet_transfer": {
    #     "task": "provider.tasks.sch_safe_wallet_transfer.transfer_bsc",
    #     "schedule": crontab(hour="*/6"),
    # },
    # "update_high_priority_balance": {
    #     "task": "provider.tasks.sch_check_wallet_balance.update_high_priority_user_balance",
    #     "schedule": crontab(minute="*/15"),
    # },
    # "block_data_bsc_update": {
    #     "task": "provider.tasks.check_block_data.get_bsc_block_data_task",
    #     "schedule": crontab(minute="*/1"),
    # },
    # "block_data_eth_update": {
    #     "task": "provider.tasks.check_block_data.get_eth_block_data_task",
    #     "schedule": crontab(minute="*/1"),
    # },
    # "block_data_tron_update": {
    #     "task": "provider.tasks.check_block_data.get_tron_block_data_task",
    #     "schedule": crontab(minute="*/1"),
    # },
    # "block_data_ltc_update": {
    #     "task": "provider.tasks.check_block_data.get_litecoin_block_data_task",
    #     "schedule": crontab(minute="*/1"),
    # },
    # "block_data_btc_update": {
    #     "task": "provider.tasks.check_block_data.get_bitcoin_block_data_task",
    #     "schedule": crontab(minute="*/1"),
    # },
    "block_data_xrp_update": {
        "task": "provider.tasks.check_block_data.get_ripple_block_data_task",
        "schedule": crontab(minute="*/1"),
    },
    # "update_mid_priority_balance": {
    #     "task": "provider.tasks.sch_check_wallet_balance.update_medium_priority_user_balance",
    #     "schedule": crontab(minute="*/2"),
    # },
    # "update_low_priority_balance": {
    #     "task": "provider.tasks.sch_check_wallet_balance.update_low_priority_user_balance",
    #     "schedule": crontab(minute="*/2"),
    # },
    # "update_no_priority_balance": {
    #     "task": "provider.tasks.sch_check_wallet_balance.update_no_priority_user_balance",
    #     "schedule": crontab(minute="*/2"),
    # },
    # "check-bsscan-every-15-minutes": {
    #     "task": "provider.tasks.sch_provider_availability.check_bsscan",
    #     "schedule": crontab(minute="*/15"),
    # },
    # "check-etherscan-every-15-minutes": {
    #     "task": "provider.tasks.sch_provider_availability.check_etherscan",
    #     "schedule": crontab(minute="*/15"),
    # },
    # "check-tron-grid-every-15-minutes": {
    #     "task": "provider.tasks.sch_provider_availability.check_tron_grid",
    #     "schedule": crontab(minute="*/15"),
    # },
    # "check-get-block-15-minutes": {
    #     "task": "provider.tasks.sch_provider_availability.check_get_block",
    #     "schedule": crontab(minute="*/15"),
    # },
    # "balance_collector": {
    #     "task": "provider.tasks.sch_safe_wallet_transfer.balance_collector_task",
    #     "schedule": crontab(hour="*/12"),
    # },
}

app.conf.timezone = 'UTC'
