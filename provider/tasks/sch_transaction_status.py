from celery import shared_task
from provider.nodes.provider_founder_service import ProviderFounderService
from django.apps import apps



def update_specific_transaction_status(transaction_data) -> dict:
    pass


@shared_task
def update_transaction_status() -> dict:
    Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
    transactions = Transaction.objects.filter(status="waiting")

    for transaction in transactions:
        result = (
            ProviderFounderService()
            .choose_worthiest_provider(transaction.blockchain)
            .get_transaction_status_with_hash(transaction.transaction_hash)
        )
        new_status = "success" if result else "failed"
        transaction.status = new_status
        transaction.save()
