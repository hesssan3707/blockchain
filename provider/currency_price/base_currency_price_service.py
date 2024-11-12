from abc import ABC, abstractmethod
from provider.models import Provider
from provider.enums import ProviderNames
from user.models.currency import Currency


class BaseCurrencyPriceService(ABC):
    def __init__(self):
        self.provider = Provider
        self.provider_names = ProviderNames
        self.currency = Currency()

    @abstractmethod
    def price_converter(self, symbol: str, convert_to: str):
        pass

    def get_provider_by_name(self, name):
        return Provider.objects.get(name=name)
