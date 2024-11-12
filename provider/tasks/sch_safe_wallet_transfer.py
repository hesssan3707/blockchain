from wallet.tasks import (
    process_safe_wallet_fee,
    safe_wallet_transfer_process,
)
from celery import shared_task
from provider.nodes.tron_grid_service import TronGridService
from wallet.utils import transfer_to_safe_wallet as transfer_amount_to_safe_wallet
from provider.nodes.provider_founder_service import ProviderFounderService
from wallet.models.wallet import Wallet
from wallet.models.wallet_balance import WalletBalance
import time
from user.models import User
from wallet.models import Transaction

@shared_task(rate_limit="5/s")
def transfer_to_safe_wallet(transaction_data) -> dict:
    return safe_wallet_transfer_process(transaction_data)


@shared_task(rate_limit="5/s")
def transfer_bsc_network_fee():
    return process_safe_wallet_fee("BSC")




@shared_task(rate_limit="5/s")
def transfer_tron_network_fee():
    process_safe_wallet_fee("TRON")


# @shared_task
# def transfer_bsc():
#     transfer_fee_data = transfer_bsc_network_fee()

#     if transfer_fee_data is not None:
#         # Assuming update_specific_transaction_status returns a Celery task
#         update_network_fee_transaction = (
#             Transaction.update_specific_transaction_status.s(transfer_fee_data)
#         )

#         safe_wallet_transfer = transfer_to_safe_wallet.s()

#         update_safe_wallet_transfer = Transaction.update_specific_transaction_status.s()

#         sync_wallet_balances_with_network = sync_user_wallet_balances.s()

#         # Apply tasks in a chain
#         ret = chain(
#             update_network_fee_transaction,
#             safe_wallet_transfer,
#             update_safe_wallet_transfer,
#             sync_wallet_balances_with_network,
#         ).apply_async(countdown=90)


# def transfer_ethereum():
#     transfer_fee_data = process_safe_wallet_fee("ETH")
#     if transfer_fee_data is not None:
#         # Assuming update_specific_transaction_status returns a Celery task
#         update_specific_transaction_status(transfer_fee_data)
#         safe_wallet_transfer = safe_wallet_transfer_process(transfer_fee_data)
#         update_specific_transaction_status(safe_wallet_transfer)

#         update_wallet_balance(safe_wallet_transfer)


# @shared_task
def balance_collector_task():
    users = User.objects.all()
    for user in users:
        balances = Transaction.get_user_balance(user, balance_collector_tr=True)
        for balance in balances:
            transfer_amount_to_safe_wallet(
                balance["currency__blockchain__name"],
                balance["wallet__public_key"],
                balance["currency__symbol"],
                balance["balance"],
            )

# @shared_task
# def transfer_ethereum():
#     provider = ProviderFounderService().choose_worthiest_provider("ETH")
#     transferable_token_balances = provider.get_transferable_token_balance()
#     for balance in transferable_token_balances:
#         balance.refresh_from_db()
#         transaction_hash = transfer_amount_to_safe_wallet(
#             "ETH",
#             balance.wallet.public_key,
#             balance.currency.symbol,
#             balance.network_balance,
#         )
#         transaction_data = {
#             "transaction_hash": transaction_hash,
#             "wallet_balance_id": balance.id,
#         }
#         Wallet.update_wallet_balance_with_data(transaction_data)
#         main_wallet_balance = WalletBalance.objects.get(
#             wallet__public_key=balance.wallet.public_key,
#             currency__symbol="ETH",
#         )
#         Wallet.update_wallet_balance(main_wallet_balance)
#         time.sleep(30)

#     transferable_coin_balances = provider.get_transferable_coin_balance()
#     for balance in transferable_coin_balances:
#         balance.refresh_from_db()
#         transaction_hash = transfer_amount_to_safe_wallet(
#             "ETH",
#             balance.wallet.public_key,
#             balance.currency.symbol,
#             balance.network_balance,
#         )
#         transaction_data = {
#             "transaction_hash": transaction_hash,
#             "wallet_balance_id": balance.id,
#         }
#         Wallet.update_wallet_balance_with_data(transaction_data)
#         time.sleep(30)

# @shared_task
# def transfer_tron():
#     provider = ProviderFounderService().choose_worthiest_provider("TRON")
#     wallets = provider.get_transferable_token_balance()
#     for balance in wallets:
#         transaction_hash = transfer_amount_to_safe_wallet(
#             "TRON",
#             balance.wallet.public_key,
#             balance.currency.symbol,
#             balance.network_balance,
#         )
#         Wallet.update_wallet_balance(balance)

#     wallets = provider.get_transferable_coin_balance()
#     for balance in wallets:
#         balance.refresh_from_db()
#         transaction_hash = transfer_amount_to_safe_wallet(
#             "TRON",
#             balance.wallet.public_key,
#             balance.currency.symbol,
#             balance.network_balance,
#         )
#         Wallet.update_wallet_balance(balance)
