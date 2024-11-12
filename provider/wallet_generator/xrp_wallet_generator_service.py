from .base_wallet_generaror_service import BaseWalletGeneratorService
from provider.enums import BlockchainName
from user.models.user import User
from user.models.blockchian import Blockchain
from pycoin.symbols.btc import network
import os
import random
from wallet.models.wallet import Wallet


class XRPWalletGeneratorService(BaseWalletGeneratorService):

    def generate_wallet(self, user: User):
        blockchain = Blockchain.objects.get(name=BlockchainName.XRP.name)
        main_wallet = os.environ.get("XRP_MAIN_WALLET_PUBLIC_KEY")
        max_attempts = 50
        for _ in range(max_attempts):
            memo = random.randint(1, 2**32 - 1)
            if not Wallet.objects.filter(memo=memo).exists():
                return Wallet.objects.create(
                    user=user,
                    public_key=main_wallet,
                    blockchain=blockchain,
                    memo=memo,
                )
