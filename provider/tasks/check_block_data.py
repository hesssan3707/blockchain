from celery import shared_task
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory


@shared_task()
def get_bsc_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service("Bsscan").check_block_data()


@shared_task()
def get_eth_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service(
        "Etherscan"
    ).check_block_data()


@shared_task()
def get_tron_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service(
        "Tron_grid"
    ).check_block_data()


@shared_task()
def get_litecoin_block_data_task():
    ThirdPartyProviderFactory().create_third_party_service(
        "Litecoin"
    ).check_block_data()