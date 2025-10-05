from django.core.exceptions import ObjectDoesNotExist

class BlockchainNotFoundException(Exception):
    """Exception raised when a blockchain is not found."""

    def __init__(self, message="Blockchain not found", *args, **kwargs):
        self.message = message
        super().__init__(*args, **kwargs)
