from celery import shared_task
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory


@shared_task()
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
