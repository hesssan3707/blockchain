from .base_currency_price_service import BaseCurrencyPriceService
from provider.models import Provider
from provider.enums import BlockchainName
import logging
import requests


class CoinMarketCapService(BaseCurrencyPriceService):

    def __init__(self):
        super().__init__()
        self.provider = self.get_provider_by_name(
            self.provider_names.COIN_MARKET_CAP.value
        )

    def price_converter(self, symbol: str, convert_to: str):

        provider = self.provider
        url = f"{provider.url}/v1/cryptocurrency/quotes/latest"

        params = {"symbol": symbol, "convert": convert_to}

        headers = {
            "X-CMC_PRO_API_KEY": provider.api_key,
        }

        try:
            response = requests.get(url, params=params, headers=headers)

            if response.status_code == 200:

                data = response.json()
                coin_data = data["data"][str(symbol)]
                converted_price = coin_data["quote"][convert_to.upper()]["price"]
                return converted_price

            else:
                return "Failed to fetch coin data"

        except requests.exceptions.RequestException as e:
            logging.error(f"An error occurred in coin market cap: {e}")
            raise e

    def get_token_prices(self, symbols):

        url = f"{self.provider.url}/v2/cryptocurrency/quotes/latest"

        params = {"symbol": ",".join(symbols), "convert": "USD"}
        headers = {
            "X-CMC_PRO_API_KEY": self.provider.api_key,
        }

        try:
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()

            data = response.json()

            if "data" in data:
                prices = {
                    entry["symbol"]: entry["quote"]["USD"]["price"]
                    for entry in data["data"]
                }
                return prices
            else:
                raise ValueError("Invalid response from CoinMarketCap API")

        except requests.exceptions.RequestException as req_err:
            print(f"Error making the request to CoinMarketCap: {req_err}")
            raise
