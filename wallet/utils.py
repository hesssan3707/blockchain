from provider.currency_price.coin_market_cap_service import CoinMarketCapService
from django.apps import apps


from provider.nodes.provider_founder_service import ProviderFounderService
from user.exceptions import BlockchainNotFoundException
from user.models import User
from blockchain.models import Blockchain
from wallet.models import Income
from setting.models import Setting
from wallet.exceptions import WalletNotFoundException
import os
from provider.exchanges.nobitex import Nobitex
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory


BSC_SAFE_WALLET = os.environ.get("BSC_SAFE_WALLET_PUBLIC_KEY")
ETH_SAFE_WALLET = os.environ.get("ETH_SAFE_WALLET_PUBLIC_KEY")
TRON_SAFE_WALLET = ""

BSC_FEE_WALLET = {
    "address": os.environ.get("BSC_SMALL_WITHDRAWAL_PUBLIC_KEY"),
    "private_key": os.environ.get("BSC_SMALL_WITHDRAWAL_PRIVATE_KEY"),
}
ETH_FEE_WALLET = {
    "address": os.environ.get("ETH_WITHDRAWAL_PUBLIC_KEY"),
    "private_key": os.environ.get("ETH_WITHDRAWAL_PRIVATE_KEY"),
}
TRON_FEE_WALLET = ""


def pay_fee_automatic(blockchain_name: str, reception_wallet):
    fee_wallets = {
        "BSC": BSC_FEE_WALLET,
        "ETH": ETH_FEE_WALLET,
        "TRON": TRON_FEE_WALLET,
    }

    fee_wallet = fee_wallets.get(blockchain_name)
    if fee_wallet is None:
        raise ValueError(f"Unknown blockchain: {blockchain_name}")

    provider = ProviderFounderService().choose_worthiest_provider(blockchain_name)
    amount = provider.get_fee_price_in_network_coin()
    transaction_hash = provider.create_transaction(
        sender_address=fee_wallet["address"],
        recipient_address=reception_wallet,
        amount=amount,
        tx_type="network_fee",
        private_key=fee_wallet["private_key"],
    )
    return transaction_hash


def transfer_to_safe_wallet(blockchain_name, sender_address, currency_symbol, amount):
    safe_wallets = {
        "BSC": os.environ.get("BSC_SAFE_WALLET_PUBLIC_KEY"),
        "ETH": os.environ.get("ETH_SAFE_WALLET_PUBLIC_KEY"),
        "TRON": os.environ.get("TRON_SAFE_WALLET_PUBLIC_KEY"),
        "BTC": os.environ.get("BTC_SAFE_WALLET_PUBLIC_KEY"),
        "LTC": os.environ.get("LTC_SAFE_WALLET_PUBLIC_KEY"),
    }

    safe_wallet = safe_wallets.get(blockchain_name)
    # safe_wallet = Nobitex().get_wallet_address(blockchain_name)[8:]
    try:
        if safe_wallet is None:
            raise ValueError(f"Unknown blockchain: {blockchain_name}")
        provider = ThirdPartyProviderFactory().create_third_party_service(
            blockchain_name
        )

        transaction_hash = provider.create_transaction(
            sender_address,
            safe_wallet,
            amount,
            currency_symbol,
            tx_type="balance_collector",
            sync_transaction=True,
        )

        return transaction_hash

    except Exception as e:
        print(f"Error transferring funds: {e}")




def get_transaction_fee(provider, transaction_hash):
    return provider.get_transaction_fee_with_transaction_hash(transaction_hash)


def get_blockchain(blockchain_name):
    return Blockchain.objects.get(name=blockchain_name)


def get_currency(currency_symbol):
    Currency = apps.get_model(app_label="user", model_name="Currency")
    return Currency.objects.get(symbol=currency_symbol)


def get_user(user_identifier):
    return User.objects.get(identifier=user_identifier)


def create_income(user, blockchain, currency, amount, income_type="surcharge_fee"):
    Income.objects.create(
        user=user,
        blockchain=blockchain,
        currency=currency,
        type=income_type,
        amount=amount,
    )


def get_withdrawal_wallet(blockchain_name, amount):
    withdrawal_wallets = {
        "BSC": {
            "public_key": os.environ.get("BSC_SMALL_WITHDRAWAL_PUBLIC_KEY"),
            "private_key": os.environ.get("BSC_SMALL_WITHDRAWAL_PRIVATE_KEY"),
        },
        "ETH": {
            "public_key": os.environ.get("ETH_SMALL_WITHDRAWAL_PUBLIC_KEY"),
            "private_key": os.environ.get("ETH_SMALL_WITHDRAWAL_PRIVATE_KEY"),
        },
        "TRON": {
            "public_key": os.environ.get("TRON_SMALL_WITHDRAWAL_PUBLIC_KEY"),
            "private_key": os.environ.get("TRON_SMALL_WITHDRAWAL_PRIVATE_KEY"),
        },
        "LTC": {
            "public_key": os.environ.get("LTC_SMALL_WITHDRAWAL_PUBLIC_KEY"),
            "private_key": os.environ.get("LTC_SMALL_WITHDRAWAL_PRIVATE_KEY"),
        },
        "BTC": {
            "public_key": os.environ.get("BTC_SMALL_WITHDRAWAL_PUBLIC_KEY"),
            "private_key": os.environ.get("BTC_SMALL_WITHDRAWAL_PRIVATE_KEY"),
        },
        "XRP": {
            "public_key": os.environ.get("XRP_SMALL_WITHDRAWAL_PUBLIC_KEY"),
            "private_key": os.environ.get("XRP_SMALL_WITHDRAWAL_PRIVATE_KEY"),
        },
    }
    if Setting.objects.filter(key="confirmation_required_amount").exists():
        required_amount = int(
            Setting.objects.get(key="confirmation_required_amount").value
        )
        if amount >= required_amount:
            withdrawal_wallets = {
                "BSC": {
                    "public_key": os.environ.get("BSC_BIG_WITHDRAWAL_PUBLIC_KEY"),
                    "private_key": os.environ.get("BSC_BIG_WITHDRAWAL_PRIVATE_KEY"),
                },
                "ETH": {
                    "public_key": os.environ.get("ETH_BIG_WITHDRAWAL_PUBLIC_KEY"),
                    "private_key": os.environ.get("ETH_BIG_WITHDRAWAL_PRIVATE_KEY"),
                },
                "TRON": {
                    "public_key": os.environ.get("TRON_BIG_WITHDRAWAL_PUBLIC_KEY"),
                    "private_key": os.environ.get("TRON_BIG_WITHDRAWAL_PRIVATE_KEY"),
                },
                "LTC": {
                    "public_key": os.environ.get("LTC_BIG_WITHDRAWAL_PUBLIC_KEY"),
                    "private_key": os.environ.get("LTC_BIG_WITHDRAWAL_PRIVATE_KEY"),
                },
                "BTC": {
                    "public_key": os.environ.get("BTC_BIG_WITHDRAWAL_PUBLIC_KEY"),
                    "private_key": os.environ.get("BTC_BIG_WITHDRAWAL_PRIVATE_KEY"),
                },
                "XRP": {
                    "public_key": os.environ.get("XRP_BIG_WITHDRAWAL_PUBLIC_KEY"),
                    "private_key": os.environ.get("XRP_BIG_WITHDRAWAL_PRIVATE_KEY"),
                },
            }

    withdrawal_wallet = withdrawal_wallets.get(blockchain_name, None)

    if withdrawal_wallet is None:
        raise BlockchainNotFoundException(
            "Withdrawal wallet not found for the specified blockchain"
        )

    return withdrawal_wallet



def get_user_wallet(blockchain_name, user_identifier):
    user = User.objects.get(identifier=user_identifier)
    Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
    try:
        user_wallet = Wallet.objects.get(user=user, blockchain__name=blockchain_name)
    except:
        raise WalletNotFoundException
    return user_wallet
