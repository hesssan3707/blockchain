from celery import shared_task
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory
from blockchain.models import Blockchain
from django_redis import get_redis_connection
import time

@shared_task(name="get_bsc_block_data_task")
def get_bsc_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service("BSC").check_block_data()


@shared_task()
def get_eth_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service("ETH").check_block_data()


@shared_task()
def get_tron_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service("TRON").check_block_data()


@shared_task()
def get_litecoin_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service("LTC").check_block_data()


@shared_task()
def get_bitcoin_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service("BTC").check_block_data()


@shared_task()
def get_ripple_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service("XRP").check_block_data()

@shared_task(bind=True, name="smart_blockchain_sync_task")
def smart_blockchain_sync_task(self, blockchain_id):
    redis = get_redis_connection("default")
    lock_key = f"blockchain_monitor_lock:{blockchain_id}"
    lock = redis.lock(lock_key, timeout=300, blocking_timeout=1)

    if not lock.acquire(blocking=False):
        print(f"Task already running for blockchain {blockchain_id}")
        return

    try:
        blockchain = Blockchain.objects.get(id=blockchain_id)
        task_id = f"blockchain_sync_{blockchain.name.lower()}"
        if(blockchain.is_active):
            ThirdPartyProviderFactory().create_third_party_service(blockchain.name.upper()).check_block_data()
            delay_seconds = 0 if blockchain.bpm >= 45 else 1/blockchain.bpm*60
            # خودش رو با تاخیر مشخص دوباره بندازه تو صف
            self.apply_async([blockchain_id], countdown=delay_seconds, queue=f"{blockchain.name.lower()}_queue" , task_id=task_id)

    finally:
        lock.release()