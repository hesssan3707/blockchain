from provider.enums import ProviderNames
from provider.nodes.provider_base_service import ProviderBaseService
from ..nodes.etherscan_service import EtherscanService
from ..nodes.tron_grid_service import TronGridService
from ..nodes.bsscan_service import BsscanService
from ..nodes.getblock_service import GetblockService
from ..nodes.litecoin_service import LitecoinService
from ..nodes.bitcoin_service import BitcoinService

class ThirdPartyProviderFactory:

    def __init__(self):
        self.provider_names = ProviderNames
        self.base_provider_service = ProviderBaseService

    def create_third_party_service(self, provider_name):

        if provider_name == self.provider_names.ETHERSCAN.value:
            return EtherscanService()
        elif provider_name == self.provider_names.TRON_GRID.value:
            return TronGridService()
        elif provider_name == self.provider_names.BSSCAN.value:
            return BsscanService()
        elif provider_name == self.provider_names.LITECOIN.value:
            return LitecoinService()
        elif provider_name == self.provider_names.BITCOIN.value:
            return BitcoinService()
        elif provider_name == self.provider_names.GETBLOCK.value:
            return GetblockService()
        else:
            raise ValueError(f"Unsupported provider: {provider_name}")
