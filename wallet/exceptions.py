class WalletNotFoundException(Exception):
    def __init__(self, message="Wallet not found", *args, **kwargs):
        self.message = message
        super().__init__(*args, **kwargs)
