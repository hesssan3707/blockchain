from enum import Enum


class BlockchainName(Enum):
    BSC = "BSC"
    TRON = "TRON"
    ETH = "ETH"
    LTC = "LTC"
    BTC = "BTC"
    ALL = "ALL"


class ProviderNames(Enum):
    ETHERSCAN = "Etherscan"
    TRON_GRID = "Tron_grid"
    BSSCAN = "Bsscan"
    LITECOIN = "Litecoin"
    BITCOIN = "Bitcoin"

    GETBLOCK = "Getblock"
    COIN_MARKET_CAP = "CoinMarketCap"
