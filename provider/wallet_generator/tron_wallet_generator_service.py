from .base_wallet_generaror_service import BaseWalletGeneratorService
from tronpy.keys import PrivateKey
from eth_keyfile import create_keyfile_json
from tronpy import Tron
from typing import Optional
from provider.enums import BlockchainName
from blockchain.models import Blockchain
from user.models import User


# import ecdsa
# from ecdsa import SigningKey, SECP256k1
# from base58 import b58encode_check


class TRONWalletGeneratorService(BaseWalletGeneratorService):

    def generate_wallet(self, user:User):
        blockchain = Blockchain.objects.get(name=BlockchainName.TRON.name)

        if not self.does_user_have_wallet(user.id, blockchain.id):
            wallet = Tron().generate_address_with_mnemonic()

            wallet_info = wallet[0]
            mnemonic_phrase = wallet[1]
            mnemonic = ", ".join(mnemonic_phrase.split())
            address = wallet_info["base58check_address"]
            private_key = wallet_info["private_key"]
            public_key = wallet_info["public_key"]

            return self.store_new_wallet(
                address, private_key, user, blockchain, mnemonic
            )
        return "None"
