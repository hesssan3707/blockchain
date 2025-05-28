from provider.enums import ProviderNames, BlockchainName
from provider.nodes.provider_base_service import ProviderBaseService
from ..nodes.etherscan_service import EtherscanService
from ..nodes.tron_grid_service import TronGridService
from ..nodes.bsscan_service import BsscanService
from ..nodes.litecoin_service import LitecoinService
from ..nodes.bitcoin_service import BitcoinService
from ..nodes.ripple_service import RippleService

class ThirdPartyProviderFactory:

    def __init__(self):
        self.provider_names = ProviderNames
        self.base_provider_service = ProviderBaseService
        self.blockchain_names = BlockchainName

    def create_third_party_service(self, provider_name):

        provider_name = provider_name.upper()
        if provider_name == self.blockchain_names.ETH.value:
            return EtherscanService()
        elif provider_name == self.blockchain_names.TRON.value:
            return TronGridService()
        elif provider_name == self.blockchain_names.BSC.value:
            return BsscanService()
        elif provider_name == self.blockchain_names.LTC.value:
            return LitecoinService()
        elif provider_name == self.blockchain_names.BTC.value:
            return BitcoinService()
        elif provider_name == self.blockchain_names.XRP.value:
            return RippleService()
        else:
            raise ValueError(f"Unsupported provider: {provider_name}")
