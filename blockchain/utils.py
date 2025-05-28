from provider.currency_price.coin_market_cap_service import CoinMarketCapService
from provider.tasks.check_block_data import smart_blockchain_sync_task
from app.celery import app
from django.apps import apps

def activate_blockchain_sync_task(blockchain):
    task_id = f"blockchain_sync_{blockchain.name.lower()}"
    smart_blockchain_sync_task.apply_async(
        args=[blockchain.id],
        queue=f"{blockchain.name.lower()}_queue",  # یا صف پیش‌فرض
        task_id=task_id
    )

def kill_blockchain_sync(blockchain):
    task_id = f"blockchain_sync_{blockchain.name.lower()}"
    app.control.revoke(task_id, terminate=True)

# def is_task_active(task_id):
#     i = app.control.inspect()
#     active_tasks = i.active()
#     print(active_tasks)
#     if not active_tasks:
#         return False
#     for worker_tasks in active_tasks.values():
#         print(worker_tasks)
#         for task in worker_tasks:
#             print(33333)
#             if task.get("id") == task_id:
#                 return True
#     return False

def is_task_active(task_name):
    i = app.control.inspect()
    active_tasks = i.active()
    if not active_tasks:
        return False
    for worker_tasks in active_tasks.values():
        for task in worker_tasks:
            # چک کردن نام تسک
            if task.get("name") == task_name:
                return True
    return False
