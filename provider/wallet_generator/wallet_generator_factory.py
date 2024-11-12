

class WalletGeneratorFactory:

    def create_wallet_generator_service(self, blockchain_name):
        from provider.enums import BlockchainName
        from .bsc_wallet_generator_service import BSCWalletGeneratorService
        from .eth_wallet_generator_service import ETHWalletGeneratorService
        from .tron_wallet_generator_service import TRONWalletGeneratorService
        from .ltc_wallet_generator_service import LTCWalletGeneratorService
        from .btc_wallet_generator_service import BTCWalletGeneratorService
        from .xrp_wallet_generator_service import XRPWalletGeneratorService

        if blockchain_name == BlockchainName.BSC.name:
            return BSCWalletGeneratorService()
        elif blockchain_name == BlockchainName.ETH.name:
            print(BlockchainName.ETH.name)
            return ETHWalletGeneratorService()
        elif blockchain_name == BlockchainName.TRON.name:
            return TRONWalletGeneratorService()
        elif blockchain_name == BlockchainName.LTC.name:
            return LTCWalletGeneratorService()
        elif blockchain_name == BlockchainName.BTC.name:
            return BTCWalletGeneratorService()
        elif blockchain_name == BlockchainName.XRP.name:
            return XRPWalletGeneratorService()
        else:
            raise ValueError(f"We cant crate wallet for: {blockchain_name} blockchain")
