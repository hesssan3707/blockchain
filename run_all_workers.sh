#!/bin/bash

# تنظیمات مشترک برای تمام وورکرها
COMMON_ARGS="--loglevel=info --task-events --worker-prefetch-multiplier=1 --max-tasks-per-child=100"

# اجرای یک وورکر برای هر صف در پنجره جدا
celery -A app worker -Q btc_queue $COMMON_ARGS --hostname=worker_btc@%h &
celery -A app worker -Q eth_queue $COMMON_ARGS --hostname=worker_eth@%h &
celery -A app worker -Q bsc_queue $COMMON_ARGS --hostname=worker_bsc@%h &
celery -A app worker -Q ltc_queue $COMMON_ARGS --hostname=worker_ltc@%h &
celery -A app worker -Q xrp_queue $COMMON_ARGS --hostname=worker_xrp@%h &
celery -A app worker -Q tron_queue $COMMON_ARGS --hostname=worker_tron@%h &
celery -A app worker -Q default $COMMON_ARGS --hostname=worker_default@%h &
