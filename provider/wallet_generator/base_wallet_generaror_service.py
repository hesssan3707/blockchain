import abc
from abc import ABC
from wallet.models.wallet import Wallet
from wallet.models.wallet_balance import WalletBalance


class BaseWalletGeneratorService(ABC):

    @abc.abstractmethod
    def generate_wallet(self, user):
        pass

    def store_new_wallet(self, public_key, private_key, user, blockchain, mnemonic):
        wallet = Wallet.objects.create(
            user=user,
            private_key=private_key,
            public_key=public_key,
            blockchain=blockchain,
            mnemonic=mnemonic,
        )
        return wallet

    def does_user_have_wallet(self, user_id, blockchain_id):
        return Wallet.objects.filter(
            user_id=user_id, blockchain_id=blockchain_id, is_active=True
        ).exists()
