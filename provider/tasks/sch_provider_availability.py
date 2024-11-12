from celery import shared_task
from provider.nodes.bsscan_service import BsscanService
from provider.nodes.etherscan_service import EtherscanService
from provider.nodes.tron_grid_service import TronGridService
from provider.nodes.getblock_service import GetblockService
from provider.exceptions import ProviderNotFoundException
from provider.models import Provider
from provider.enums import ProviderNames
import json


@shared_task
def check_provider(provider_name, provider_service):
    provider = get_provider_with_name(provider_name)
    provider_data = provider_to_dict(provider)

    if not provider_service.health_check():
        provider_data["is_active"] = 0
    elif provider_data["is_active"] == 0:
        provider_data["is_active"] = 1

    update_provider_from_dict(provider, provider_data)

    return provider_data


@shared_task
def check_bsscan():
    check_provider(ProviderNames.BSSCAN.value, BsscanService())


@shared_task
def check_etherscan():
    check_provider(ProviderNames.ETHERSCAN.value, EtherscanService())


@shared_task
def check_tron_grid():
    check_provider(ProviderNames.TRON_GRID.value, TronGridService())


@shared_task
def check_get_block():
    check_provider(ProviderNames.GETBLOCK.value, GetblockService())


def get_provider_with_name(provider_name):
    try:
        return Provider.objects.get(name=provider_name)
    except Provider.DoesNotExist:
        raise ProviderNotFoundException


def provider_to_dict(provider):
    return {
        "id": provider.id,
        "provider_name": provider.name,
        "is_active": provider.is_active,
    }


def update_provider_from_dict(provider, data):
    provider.is_active = data["is_active"]
    provider.save()
