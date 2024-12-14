from etebareshahr_dapp.celery import app
from celery import shared_task
from wallet.utils import (
    pay_fee_automatic,
    transfer_to_safe_wallet,
    get_user_wallet,
    get_transaction_fee,
    get_withdrawal_wallet,
    get_blockchain,
    get_currency,
    get_user,
    create_income,
)
from django.db.models import F
from provider.nodes.provider_founder_service import ProviderFounderService
from django.db import transaction as db_transaction
from provider.tasks.withdrawal_transaction import withdrawal as withdrawal_task
from django.apps import apps
from utils import ErrorResponse
from provider.tasks.direct_transaction import create_withdraw_transaction_task
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory
from django.db.models import Min, Max
from django.utils import timezone
from datetime import timedelta


def process_safe_wallet_fee(blockchain_name):
    provider = ProviderFounderService().choose_worthiest_provider(blockchain_name)
    transferable_balance = provider.get_balance()
    if transferable_balance is not None:
        fee_transaction_hash = pay_fee_automatic(
            blockchain_name, transferable_balance.wallet.public_key
        )
        transfer_data = {
            "transaction_hash": fee_transaction_hash,
            "wallet_balance_id": transferable_balance.id,
        }
        return transfer_data
    return None


def safe_wallet_transfer_process(transaction_data):
    WalletBalance = apps.get_model(app_label="wallet", model_name="WalletBalance")
    Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
    fee_transaction_hash = transaction_data.get("transaction_hash")
    wallet_balance_id = transaction_data.get("wallet_balance_id")

    network_fee_transaction = Transaction.objects.get(
        transaction_hash=fee_transaction_hash
    )
    wallet_balance = WalletBalance.objects.get(id=wallet_balance_id)
    wallet = wallet_balance.wallet

    if network_fee_transaction.status == "success":

        blockchain_name = wallet.blockchain.name
        sender_address = wallet.public_key
        currency_symbol = wallet_balance.currency.symbol
        amount = wallet_balance.network_balance
        # Assuming transfer_to_safe_wallet returns the safe_wallet_transaction_hash
        try:
            safe_wallet_transaction_hash = transfer_to_safe_wallet(
                blockchain_name, sender_address, currency_symbol, amount
            )

            transaction_data = {
                "transaction_hash": safe_wallet_transaction_hash,
                "wallet_balance_id": wallet_balance_id,
            }
            return transaction_data
        except Exception as e:
            raise e
    else:
        raise Exception("Network fee transaction failed")




def withdrawal(
    id,
    recipient_address: str,
    amount: float,
    blockchain_name: str,
    currency_symbol: str,
    user_identifier: str,
    agreed_fee: float,
    memo=None,
):
    user = get_user(user_identifier)
    final_amount = amount - agreed_fee
    Currency = apps.get_model(app_label="user", model_name="Currency")
    provider = ThirdPartyProviderFactory().create_third_party_service(blockchain_name)
    currency = Currency.objects.get(
        symbol=currency_symbol, blockchain__name=blockchain_name
    )
    main_wallet = get_withdrawal_wallet(blockchain_name, final_amount).get("public_key")
    if currency.symbol == "XRP":
        transaction_object = provider.create_transaction(
            main_wallet,
            recipient_address,
            final_amount,
            currency_symbol,
            memo=memo,
            user=user,
        )
    else:
        transaction_object = provider.create_transaction(
            main_wallet, recipient_address, final_amount, currency_symbol, user=user
        )
    transaction_object.transaction_id = id
    transaction_object.save()
    create_withdraw_transaction_task.delay(transaction_object.id)
    return transaction_object.transaction_id


def swap(
    user_identifier: str,
    amount: float,
    blockchain_name: str,
    currency_source: str,
    currency_dest: str,
):
    Currency = apps.get_model(app_label="user", model_name="Currency")
    currency_source = Currency.objects.get(
        symbol=currency_source, blockchain__name=blockchain_name
    )
    currency_source = Currency.objects.get(
        symbol=currency_dest, blockchain__name=blockchain_name
    )
    user = get_user(user_identifier)
    provider = ThirdPartyProviderFactory().create_third_party_service(blockchain_name)
    user_balance = provider.get_balance(user, currency_source)

    if user_balance > amount:
        transaction_object = provider.swap_currency(
            user_identifier, amount, blockchain_name, currency_source, currency_dest
        )
        return transaction_object.uuid


@shared_task()
def check_and_fetch_missing_blocks():
    BlockHistory = apps.get_model(app_label="wallet", model_name="BlockHistory")
    Blockchain = apps.get_model(app_label="user", model_name="Blockchain")

    blockchains = Blockchain.objects.all()

    for blockchain in blockchains:
        block_numbers_qs = BlockHistory.objects.filter(blockchain=blockchain)

        if not block_numbers_qs.exists():
            continue

        min_block = block_numbers_qs.aggregate(Min("number"))["number__min"]
        max_block = block_numbers_qs.aggregate(Max("number"))["number__max"]

        full_block_range = set(range(min_block, max_block + 1))

        existing_blocks = set(block_numbers_qs.values_list("number", flat=True))

        missing_blocks = full_block_range - existing_blocks
        if missing_blocks:
            ThirdPartyProviderFactory().create_third_party_service(
                blockchain.name
            ).check_block_data(missing_blocks)

        # Delete old block records (e.g., older than 1 days)
        cutoff_date = timezone.now() - timedelta(days=1)
        BlockHistory.objects.filter(
            blockchain=blockchain, created_at__lt=cutoff_date
        ).delete()
