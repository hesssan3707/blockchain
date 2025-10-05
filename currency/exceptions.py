from django.core.exceptions import ObjectDoesNotExist

class CurrencyNotFoundException(Exception):
    def __init__(self, currency_symbol):
        self.message = f"{currency_symbol} Currency Not Found"
        super().__init__(self.message)

