from .provider_base_service import ProviderBaseService


class GetblockService(ProviderBaseService):

    def __init__(self):
        super().__init__()
        self.provider = self.get_provider_by_name(self.provider_names.GETBLOCK.value)
        # self.blockchain_name = BlockchainName
        # self.web3 = Web3()

    def get_base_url(self):
        return self.provider.url

    def get_api_key(self):
        return self.provider.api_key

    def create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol=None,
        tx_type="withdrawal",
    ):
        pass

    def broadcast_transaction(self, signed_transaction):
        pass

    def create_wallet(self):
        pass

    def get_balance(self):
        pass

    def health_check(self):
        pass

    def get_transaction_status_with_hash(self, transaction_hash: str):
        pass

    def get_fee_price_in_network_coin(self):
        pass

    def create_transaction_with_private_key(
        self,
        sender_address,
        sender_private_key,
        recipient_address,
        amount,
        token_symbol="BNB",
        tx_type="withdrawal",
    ):
        pass

    def get_transaction_detail_with_transaction_hash(self, transaction_hash):
        pass

    def get_transaction_fee_with_transaction_hash(self, transaction_hash):
        pass
