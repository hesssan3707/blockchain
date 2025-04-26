from .base_wallet_generaror_service import BaseWalletGeneratorService
from eth_account import Account
from mnemonic import Mnemonic
from web3 import Web3
from user.models import User
from provider.enums import BlockchainName
from blockchain.models import Blockchain
from eth_utils import to_checksum_address


class ETHWalletGeneratorService(BaseWalletGeneratorService):

    def generate_wallet(self, user: User):
        blockchain = Blockchain.objects.get(name=BlockchainName.ETH.name)
        if not self.does_user_have_wallet(user.id, blockchain.id):

            mnemonic = self.__generate_mnemonic()
            private_key = self.__get_private_key_from_mnemonic(mnemonic)
            public_key = self.__get_public_key_from_private_key(private_key)

            address = to_checksum_address(public_key)

            if Web3.is_address(address):
                return self.store_new_wallet(
                    address, private_key, user, blockchain, ", ".join(mnemonic.split())
                )
        return None

    def __generate_mnemonic(self):
        Account.enable_unaudited_hdwallet_features()
        return Mnemonic("english").generate()

    def __get_private_key_from_mnemonic(self, mnemonic):
        account = Account.from_mnemonic(mnemonic)
        return account._private_key.hex()

    def __get_public_key_from_private_key(self, private_key):
        return Account.from_key(private_key).address
