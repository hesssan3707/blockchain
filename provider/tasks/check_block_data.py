from celery import shared_task
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory
from blockchain.models import Blockchain
from django_redis import get_redis_connection
from blockchain.utils import activate_blockchain_sync,is_task_active
import time

@shared_task(name="bsc_blockchain_sync_task")
def bsc_blockchain_sync_task():
    try:
        if not is_task_active("blockchain_sync_bsc"):
            blockchain = Blockchain.objects.get(name__iexact='BSC', is_active=True)
            activate_blockchain_sync(blockchain)
    except Blockchain.DoesNotExist:
        raise Exception("Blockchain 'BSC' not found. Task failed.")

@shared_task(name="eth_blockchain_sync_task")
def eth_blockchain_sync_task():
    try:
        if not is_task_active("blockchain_sync_eth"):
            blockchain = Blockchain.objects.get(name__iexact='ETH', is_active=True)
            activate_blockchain_sync(blockchain)
    except Blockchain.DoesNotExist:
        raise Exception("Blockchain 'ETH' not found. Task failed.")

@shared_task(name="tron_blockchain_sync_task")
def tron_blockchain_sync_task():
    try:
        if not is_task_active("blockchain_sync_tron"):
            blockchain = Blockchain.objects.get(name__iexact='TRON', is_active=True)
            activate_blockchain_sync(blockchain)
    except Blockchain.DoesNotExist:
        raise Exception("Blockchain 'TRON' not found. Task failed.")

@shared_task(name="ltc_blockchain_sync_task")
def ltc_blockchain_sync_task():
    try:
        if not is_task_active("blockchain_sync_ltc"):
            blockchain = Blockchain.objects.get(name__iexact='LTC', is_active=True)
            activate_blockchain_sync(blockchain)
    except Blockchain.DoesNotExist:
        raise Exception("Blockchain 'LTC' not found. Task failed.")

@shared_task(name="btc_blockchain_sync_task")
def btc_blockchain_sync_task():
    try:
        if not is_task_active("blockchain_sync_btc"):
            blockchain = Blockchain.objects.get(name__iexact='BTC', is_active=True)
            activate_blockchain_sync(blockchain)
    except Blockchain.DoesNotExist:
        raise Exception("Blockchain 'BTC' not found. Task failed.")

@shared_task(name="xrp_blockchain_sync_task")
def xrp_blockchain_sync_task():
    try:
        if not is_task_active("blockchain_sync_xrp"):
            blockchain = Blockchain.objects.get(name__iexact='XRP', is_active=True)
            activate_blockchain_sync(blockchain)
    except Blockchain.DoesNotExist:
        raise Exception("Blockchain 'XRP' not found. Task failed.")

@shared_task(bind=True, name="smart_blockchain_sync_task", max_retries=3, default_retry_delay=10)
def smart_blockchain_sync_task(self, blockchain_id):
    redis = get_redis_connection("default")
    lock_key = f"blockchain_monitor_lock:{blockchain_id}"
    lock = redis.lock(lock_key, timeout=300, blocking_timeout=1)

    if not lock.acquire(blocking=False):
        print(f"Task already running for blockchain {blockchain_id}")
        return

    try:
        blockchain = Blockchain.objects.get(id=blockchain_id)

        if not blockchain.is_active:
            print(f"Blockchain {blockchain.name} is inactive.")
            return

        task_id = f"blockchain_sync_{blockchain.name.lower()}"

        # اجرای منطق اصلی (مثلاً سینک بلاک‌ها)
        try:
            service = ThirdPartyProviderFactory().create_third_party_service(blockchain.name.upper())
            service.check_block_data()
        except Exception as e:
            print(f"Error while syncing blockchain data: {e}")
            raise self.retry(exc=e)

        # محاسبه تأخیر بعدی براساس bpm شبکه
        try:
            delay_seconds = 0 if blockchain.bpm >= 45 else int(60 / blockchain.bpm)
            self.apply_async(
                [blockchain_id],
                countdown=delay_seconds,
                queue=f"{blockchain.name.lower()}_queue",
                task_id=task_id
            )
        except Exception as e:
            print(f"Error while re-queuing the task: {e}")
            raise self.retry(exc=e)

    finally:
        lock.release()
