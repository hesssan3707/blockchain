from provider.nodes.provider_founder_service import ProviderFounderService
import logging
from celery import shared_task
from django.apps import apps
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory


@shared_task(bind=True, max_retries=3)
def create_transaction_with_private_key(
    self,
    blockchain_name: str,
    sender_wallet_public_key: str,
    sender_wallet_private_key: str,
    recipient_address: str,
    amount: float,
    currency_symbol: str,
):
    try:
        transaction_hash = (
            ProviderFounderService()
            .choose_worthiest_provider(blockchain_name)
            .create_transaction_with_private_key(
                sender_wallet_public_key,
                sender_wallet_private_key,
                recipient_address,
                amount,
                currency_symbol,
            )
        )
        return {
            "blockchain_name": blockchain_name,
            "transaction_hash": transaction_hash,
        }
    except Exception as exception:
        # Retry the task if an exception occurs
        if self.request.retries == self.max_retries:
            logging.error(
                f"Max retries ({self.max_retries}) reached for create_transaction_with_private_key. Logging failure."
            )
            return None
        raise self.retry(exc=exception)


@shared_task()
def create_withdraw_transaction_task(transaction_id):
    Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
    transaction = Transaction.objects.get(id=transaction_id)
    if transaction.currency.symbol == "XRP":
        transaction_hash = (
            ThirdPartyProviderFactory()
            .create_third_party_service(transaction.blockchain.name)
            ._create_transaction(
                transaction.wallet.public_key,
                transaction.external_wallet,
                transaction.value,
                memo=transaction.memo,
            )
        )
    else:
        transaction_hash = (
            ThirdPartyProviderFactory()
            .create_third_party_service(transaction.blockchain.name)
            ._create_transaction(
                transaction.wallet.public_key,
                transaction.external_wallet,
                transaction.value,
                transaction.currency.symbol,
            )
        )
    transaction.transaction_hash = transaction_hash
    transaction.save()
    return transaction_hash
