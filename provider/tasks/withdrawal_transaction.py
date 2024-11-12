from .direct_transaction import create_transaction_with_private_key
from .direct_transaction_status import get_transaction_status_from_network
from celery import shared_task, chain
import time
import logging

logger = logging.getLogger(__name__)


@shared_task(rate_limit="5/s")
def withdrawal(
    blockchain_name,
    withdrawal_wallet_public_key,
    withdrawal_wallet_private_key,
    recipient_address,
    amount,
    currency_symbol,
    memo=None,
):
    try:
        create_transaction_task = create_transaction_with_private_key.s(
            blockchain_name,
            withdrawal_wallet_public_key,
            withdrawal_wallet_private_key,
            recipient_address,
            amount,
            currency_symbol,
        )
        result = chain(
            create_transaction_task, get_transaction_status_from_network.s()
        ).apply_async(count_down=60)
        transaction_status = result.get(propagate=True)["status"]
        transaction_hash = result.get(propagate=True)["transaction_hash"]
        time.sleep(65)
        return {
            "transaction_hash": transaction_hash,
            "transaction_status": transaction_status,
        }
    except Exception as e:
        logger.error(f"Error in withdrawal task: {e}")
        raise e
