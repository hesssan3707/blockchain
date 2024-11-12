from django.core.exceptions import ObjectDoesNotExist


class BlockchainNotFoundException(Exception):
    """Exception raised when a blockchain is not found."""

    def __init__(self, message="Blockchain not found", *args, **kwargs):
        self.message = message
        super().__init__(*args, **kwargs)


class CurrencyNotFoundException(Exception):
    def __init__(self, currency_symbol):
        self.message = f"{currency_symbol} Currency Not Found"
        super().__init__(self.message)


class UserNotFoundException(ObjectDoesNotExist):
    def __init__(self, message="User not found", *args, **kwargs):
        self.message = message
        super().__init__(*args, **kwargs)
