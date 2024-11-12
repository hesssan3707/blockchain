from .base_wallet_generaror_service import BaseWalletGeneratorService
from provider.enums import BlockchainName
from user.models.user import User
from user.models.blockchian import Blockchain
from bitcoinlib.wallets import Wallet
from pycoin.symbols.ltc import network
import os

class LTCWalletGeneratorService(BaseWalletGeneratorService):

    def generate_wallet(self, user: User):
        blockchain = Blockchain.objects.get(name=BlockchainName.LTC.name)
        if not self.does_user_have_wallet(user.id, blockchain.id):
            key = network.keys.bip32_seed(os.urandom(64))
            return self.store_new_wallet(key.address(), key.wif(), user, blockchain, "")
        return None
