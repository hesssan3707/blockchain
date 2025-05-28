from __future__ import absolute_import, unicode_literals
import os
from django.conf import settings
from django import setup

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')

from celery import Celery
from celery.schedules import crontab

setup()

app = Celery('app')
app.conf.enable_utc = False
app.config_from_object(settings, namespace='CELERY')

app.autodiscover_tasks(["provider.tasks.check_block_data","provider.tasks.send_transactions"])

# app.autodiscover_tasks(
#     [
#         "provider.tasks.check_block_data.get_bsc_block_data_task",
#     ],
#     force=True,
# )

# app.conf.beat_schedule = {
#     "block_data_bsc_update": {
#         "task": "provider.tasks.check_block_data.get_bsc_block_data_task",
#         "schedule": crontab(minute="*/1"),
#     },
#     "block_data_eth_update": {
#         "task": "provider.tasks.check_block_data.get_eth_block_data_task",
#         "schedule": crontab(minute="*/1"),
#     },
#     "block_data_tron_update": {
#         "task": "provider.tasks.check_block_data.get_tron_block_data_task",
#         "schedule": crontab(minute="*/1"),
#     },
#     "block_data_ltc_update": {
#         "task": "provider.tasks.check_block_data.get_litecoin_block_data_task",
#         "schedule": crontab(minute="*/1"),
#     },
#     "block_data_btc_update": {
#         "task": "provider.tasks.check_block_data.get_bitcoin_block_data_task",
#         "schedule": crontab(minute="*/1"),
#     },
#     "block_data_xrp_update": {
#         "task": "provider.tasks.check_block_data.get_ripple_block_data_task",
#         "schedule": crontab(minute="*/1"),
#     },
#     "check_and_fetch_missing_blocks": {
#         "task": "wallet.tasks.check_and_fetch_missing_blocks",
#         "schedule": crontab(minute="*/20"),
#     },
#     # "balance_collector": {
#     #     "task": "provider.tasks.sch_safe_wallet_transfer.balance_collector_task",
#     #     "schedule": crontab(hour="*/12"),
#     # },
# }

app.conf.timezone = 'UTC'
