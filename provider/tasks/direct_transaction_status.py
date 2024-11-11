from provider.nodes.provider_founder_service import ProviderFounderService
import logging
from celery.exceptions import MaxRetriesExceededError
from celery import shared_task


@shared_task(bind=True, max_retries=3)
def get_transaction_status_from_network(self, transaction_data):
    blockchain_name = transaction_data.get("blockchain_name")
    transaction_hash = transaction_data.get("transaction_hash")
    try:
        provider_service = ProviderFounderService()
        worthiest_provider = provider_service.choose_worthiest_provider(blockchain_name)
        transaction_status = worthiest_provider.get_transaction_status_with_hash(
            transaction_hash
        )
        return {"transaction_hash": transaction_hash, "status": transaction_status}

    except Exception as exception:
        if self.request.retries == self.max_retries:
            logging.error(
                f"Max retries ({self.max_retries}) reached for "
                f"get_transaction_status_from_network. Logging failure."
            )
        raise self.retry(exc=exception)
