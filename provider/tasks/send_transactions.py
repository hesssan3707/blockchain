from celery import shared_task
from celery.utils.log import get_task_logger
from celery.exceptions import Retry
import requests
import os
import logging

logger = get_task_logger(__name__)

API_URL = os.environ.get("PHP_SERVER_URL")  # آدرس API مقصد

@shared_task(bind=True, max_retries=2, default_retry_delay=20)
def send_transactions_to_php(self, transactions):
    """
    دریافت لیست دیکشنری تراکنش‌ها و ارسال به API خارجی
    """
    if not isinstance(transactions, list):
        logger.error("Invalid transactions format. Must be a list of dicts.")
        return {"status": "error", "detail": "transactions must be a list of dicts"}

    payload = {
        "transactions": transactions
    }

    try:
        response = requests.post(API_URL + '/api/services/deposits', json=payload, timeout=10 , proxies={"http": None, "https": None})
        response.raise_for_status()
        logger.info("Transactions sent successfully.")
        return {"status": "success", "response": response.json()}
    except requests.RequestException as exc:
        logger.error(f"Request failed: {exc}, retrying...")
        raise self.retry(exc=exc)
    except Exception as e:
        logger.exception("Unexpected error occurred")
        return {"status": "error", "detail": str(e)}
