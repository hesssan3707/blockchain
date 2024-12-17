import time

from rest_framework.views import APIView, status
from rest_framework.response import Response
from provider.nodes.etherscan_service import EtherscanService
from provider.nodes.tron_grid_service import TronGridService
from provider.nodes.ripple_service import RippleService
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory
from provider.nodes.provider_founder_service import ProviderFounderService
from provider.enums import ProviderNames
from provider.currency_price.coin_market_cap_service import CoinMarketCapService
from wallet.models.wallet_balance import WalletBalance
from user.models.blockchian import Blockchain
from wallet.models.transaction import Transaction
from wallet.models.wallet import Wallet
from provider.wallet_generator.wallet_generator_factory import (
    WalletGeneratorFactory,
)
from user.models.user import User
from django.shortcuts import render
from user.models.currency import Currency
from user.models.blockchian import Blockchain
from django.utils import timezone
import logging
from django.contrib.auth import get_user
from wallet.utils import transfer_to_safe_wallet as transfer_amount_to_safe_wallet
from provider.tasks.sch_check_wallet_balance import update_priority_user_balance
from provider.tasks.sch_safe_wallet_transfer import balance_collector_task
from provider.exchanges.nobitex import Nobitex
from wallet.tasks import check_and_fetch_missing_blocks
class ProviderView(APIView):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.provider_names = ProviderNames

    def get(self, request):
        print()
        ThirdPartyProviderFactory().create_third_party_service("TRON").check_block_data(
            [67908154]
        )
        # test = Transaction.get_user_balance(user, balance_collector_tr=True)
        # balance_collector_task()
        # check_block_data()
        # Get balance
        # test = (
        #     ThirdPartyProviderFactory()
        #     .create_third_party_service("XRP")
        #     .check_block_data()
        # )
        # test = Nobitex().withdrawal(
        #     "0x4381Ba61A974138613857CA5A4ca2AE8c290E98f", 1, "ETH", "ETH", "user", 0.1
        # )
        # update_priority_user_balance(100, 100, "TRON")
        # provider = ThirdPartyProviderFactory().create_third_party_service(
        #     self.provider_names.ETHERSCAN.value
        # )
        # token = provider.get_currency_with_symbol("ETH", "ETH")
        # test = provider.get_token_balance(
        #     "0x9b45249fc9e2a6f1611d23b3355a80639cde84f6", token
        # )
        # print()
        # provider = ThirdPartyProviderFactory().create_third_party_service(
        #     self.provider_names.ETHERSCAN.value
        # )
        # test = provider.pay_token_transfer_fee(
        #     "0x9b45249fc9e2a6f1611d23b3355a80639cde84f6"
        # )
        print()

        # provider = ThirdPartyProviderFactory().create_third_party_service(
        #     self.provider_names.ETHERSCAN.value
        # )
        # test = provider.get_coin_balance("0x9b45249fc9e2a6f1611d23b3355a80639cde84f6")
        # print()
        # transfer_ethereum()
        # transfer_tron()
        # transfer_bsc()

        # wallet = WalletBalance.objects.get(
        #     wallet__public_key="0x9B45249fc9E2A6f1611d23b3355a80639cDe84f6",
        #     currency__symbol="USDT",
        # )
        # Wallet.update_wallet_balance(wallet)
        # Transaction.get_transaction_status(
        #     "0x01e2e20bb03b3b5cf8b770b9684bbe03a7aadc3a3c0a0d4672175683b12b3089"
        # )

        # block_chain = Blockchain.objects.get(name="ETH")
        # token = Currency.objects.get(symbol="USDT", blockchain=block_chain)
        # test = (
        #     ProviderFounderService()
        #     .choose_worthiest_provider("ETH")
        #     .get_coin_balance(
        #         "0x9b45249fc9e2a6f1611d23b3355a80639cde84f6",
        #         token,
        #     )
        # )

        # for id, address, amount, symbol in wallets:
        #     transfer_amount_to_safe_wallet("TRON", address, symbol, amount)
        #     break
        # Send transaction
        # test = (
        #     ThirdPartyProviderFactory()
        #     .create_third_party_service(self.provider_names.LITECOIN.value)
        #     .check_block_data()
        # )
        # print(test)
        # test = (
        #     ProviderFounderService()
        #     .choose_worthiest_provider(blockchain_name="BSC")
        #     .get_fee_price_in_network_coin()
        # )
        # print(test)

        # blockchain = Blockchain.objects.get(name='TRON')
        # user = User.objects.first()
        # ranked_results = User().get_ranked_results()
        # context = {'ranked_results': ranked_results}
        # price = self.get_high_priority_user()
        # test = (
        #     ProviderFounderService()
        #     .choose_worthiest_provider("TRON")
        #     .calculate_usdt_transfer_fee(
        #         "TF8o1aeVan7JUVe4UYYwb62PN1rZy2Rr4i",
        #         "TRC9md1r5nVFNqu7rcbbM9s9a6yU3iyxhB",
        #         1,
        #         "sss",
        #     )
        # )
        # print(type(test))
        # Pass the results to the template or use them as needed
        # print(render(request, 'your_template.html', context))
        # test = (
        #     WalletGeneratorFactory()
        #     .creat_wallet_generator_service("TRON")
        #     .generate_wallet(get_user(request))
        # )
        # test = TempWallet.get_all_with_blockchain_names()
        # balances = self.check_wallet_balance()
        # self.save_wallet_balances(balances)
        # test = (ThirdPartyProviderFactory()
        # price = WalletBalance.objects.filter(temp_wallet_id=1, currency_id=3)

        # price = CoinMarketCapService().price_converter('ETH', 'USD')
        #         .create_third_party_service(self.provider_names.BSSCAN.value).get_currency_with_symbol('ETH', 'BSC')
        #         )
        # return Response({'test': "ether_scan"})
        # self.get_wallet_balances()

        # test = self.transfer_to_safe_wallet()
        # print(test)
        # user = User.objects.get(identifier="admin")
        # test = Transaction.get_user_balance(user, balance_collector_tr=True)
        # balance_collector_task()
        # test = RippleService().check_block_data()
        return Response({"test": test})

    # def transfer_to_safe_wallet(self):
    #     wallets_balances = WalletBalance.objects.filter(network_balance__gte=0.001)
    #
    #     for wallet_balance in wallets_balances:
    #         currency_symbol = wallet_balance.currency.symbol
    #         network_balance = wallet_balance.network_balance
    #
    #         currency_price_in_dollar = CoinMarketCapService().price_converter(currency_symbol, 'USD')
    #
    #         if currency_price_in_dollar * network_balance > 50:
    #             self.try_transfer(wallet_balance)
    #
    # def try_transfer(self, wallet_balance, retry_count=3):
    #     safe_wallet_service = SafeWalletService()
    #     transaction_hash = safe_wallet_service.pay_fee_automatic(
    #         wallet_balance.wallet.blockchain.name,
    #         wallet_balance.wallet.public_key
    #     )
    #
    #     time.sleep(60)  # Adjust the sleep time as needed
    #
    #     retry_attempt = 0
    #     while retry_attempt < retry_count:
    #         try:
    #             transaction = Transaction.objects.get(transaction_hash=transaction_hash)
    #             if transaction.status == 'success':
    #                 SafeWalletService().transfer_to_safe_wallet(
    #                     wallet_balance.wallet.blockchain.name,
    #                     wallet_balance.wallet.public_key,
    #                     wallet_balance.currency.symbol,
    #                     wallet_balance.network_balance
    #                 )
    #                 break  # Successful transfer, break out of the retry loop
    #             else:
    #                 logging.warning(f"Transfer failed for wallet {wallet_balance.wallet.public_key}. Retrying...")
    #                 time.sleep(60)  # Adjust the sleep time between retries if needed
    #         except Transaction.DoesNotExist:
    #             logging.warning(f"Transaction not found for wallet {wallet_balance.wallet.public_key}. Retrying...")
    #             time.sleep(60)  # Adjust the sleep time between retries if needed
    #         finally:
    #             retry_attempt += 1
    #     else:
    #         # Log an error only if all retries are exhausted
    #         logging.error(f"Transfer failed for wallet {wallet_balance.wallet.public_key} after {retry_count} retries.")
    #
    # def store_transaction(
    #         self, currency_symbol, blockchain_name, wallet_address, transaction_hash, value, transaction_type
    # ):
    #     currency = Currency.objects.get(symbol=currency_symbol)
    #     blockchain = Blockchain.objects.get(name=blockchain_name)
    #     wallet = Wallet.objects.get(public_key=wallet_address, blockchain=blockchain)
    #     Transaction.objects.create(
    #         currency=currency,
    #         blockchain=blockchain,
    #         wallet=wallet,
    #         transaction_hash=transaction_hash,
    #         value=value,
    #         type=transaction_type,
    #         checksum=Transaction().calculate_checksum(),
    #         status='waiting'
    #     )

    # def get_wallet_balances(self):
    #     wallets_balances = WalletBalance.objects.filter(network_balance__gte=0.001)
    #
    #     for wallet_balance in wallets_balances:
    #         currency_price_in_dollar = CoinMarketCapService().price_converter(wallet_balance.currency.symbol, 'USD')
    #         if currency_price_in_dollar * wallet_balance.network_balance > 5:
    #             transaction_hash = ((ProviderFounderService()
    #                                 .choose_worthiest_provider(wallet_balance.wallet.blockchain.name))
    #                                 .create_transaction())
    #             print(transaction_hash)
    #             # transaction_hash = SafeWalletService().transfer_to_safe_wallet(wallet_balance,
    #             #                                                                wallet_balance.currency)
    #             # self.save_transaction_hash(
    #             #     transaction_hash,
    #             #     wallet_balance.wallet.blockchain,
    #             #     wallet_balance.currency,
    #             #     wallet_balance.wallet,
    #             #     wallet_balance.network_balance
    #             # )
    #
    # def save_transaction_hash(self, transaction_hash, blockchain, currency, wallet, value):
    #     Transaction.objects.create(
    #         transaction_hash=transaction_hash,
    #         blockchain=blockchain,
    #         currency=currency,
    #         wallet=wallet,
    #         value=value,
    #         checksum=Transaction().calculate_checksum(),
    #         type='withdrawal',
    #         status='waiting',
    #     )
    #
    # def get_high_priority_user(self):
    #     blockchain_name = "BSC"
    #
    #     all_users = User.objects.all()
    #
    #     for user in all_users:
    #         user_id = user.id
    #         user_priority = user.priority
    #
    #         wallet = Wallet.objects.filter(user_id=user_id, blockchain__name=blockchain_name).first()
    #
    #         currencies_in_blockchain = Currency.objects.filter(blockchain__name=blockchain_name)
    #
    #         high_priority_currencies = {
    #             'wallet': wallet,
    #         }
    #
    #         for currency in currencies_in_blockchain:
    #             total_priority = currency.priority * user_priority
    #
    #             if 12 <= total_priority <= 16:
    #                 high_priority_currencies[currency.id] = {
    #                     'currency_information': currency,
    #                 }
    #                 BalanceChecker().get_balance_of_specific_wallet(currency, wallet, blockchain_name)
    #
    # def check_wallet_balance(self):
    #     wallets = self.get_all_wallets()
    #     balances_dict = {}
    #
    #     for wallet in wallets:
    #         wallet_public_key = wallet['public_key']
    #         wallet_id = wallet['id']
    #         blockchain_name = wallet['blockchain__name']
    #         balances_dict[wallet_id] = {}
    #
    #         currencies = self.get_all_currencies(blockchain_name)
    #         for token_data in currencies:
    #
    #             token_address = token_data['token_address']
    #             token_id = token_data['currency_id']
    #             currency_type = token_data['currency_type']
    #             if currency_type == 'token':
    #                 token_balance = (
    #                     ProviderFounderService()
    #                     .choose_worthiest_provider(blockchain_name)
    #                     .get_token_balance(wallet_public_key, token_address)
    #                 )
    #                 balances_dict[wallet_id][token_id] = token_balance
    #             elif currency_type == 'coin':
    #                 coin_balance = (
    #                     ProviderFounderService()
    #                     .choose_worthiest_provider(blockchain_name)
    #                     .get_coin_balance(wallet_public_key)
    #                 )
    #                 balances_dict[wallet_id][token_id] = coin_balance
    #     return balances_dict
    #
    # def save_wallet_balances(self, balances_dict):
    #     for wallet_id, token_balances in balances_dict.items():
    #         for token_id, balance in token_balances.items():
    #             currency = self.get_currency_by_id(token_id)
    #             wallet = self.get_wallet_by_id(wallet_id)
    #
    #             if currency and wallet:
    #                 wallet_balance, created = WalletBalance.objects.get_or_create(
    #                     currency=currency,
    #                     temp_wallet=wallet,
    #                     defaults={'balance': balance}
    #                 )
    #
    #                 if not created:
    #                     wallet_balance.balance = balance
    #                     wallet_balance.save()
    #             else:
    #                 print(f"Currency or Wallet not found for Wallet ID: {wallet_id}, Token ID: {token_id}")

    # def get_currency_by_id(self, currency_id):
    #     try:
    #         return Currency.objects.get(id=currency_id)
    #     except Currency.DoesNotExist:
    #         return None

    # def get_wallet_by_id(self, wallet_id):
    #     try:
    #         return TempWallet.objects.get(id=wallet_id)
    #     except TempWallet.DoesNotExist:
    #         return None

    # def get_all_wallets(self):
    #     return TempWallet().get_all_with_blockchain_names()

    # def get_all_currencies(self, blockchain_name):
    #     return Currency().get_all_currencies_with_info_by_blockchain(blockchain_name)
