from app.celery import app
from django.apps import apps

def activate_blockchain_sync(blockchain):
    from provider.tasks.check_block_data import smart_blockchain_sync_task
    task_id = f"blockchain_sync_{blockchain.name.lower()}"
    smart_blockchain_sync_task.apply_async(
        args=[blockchain.id],
        queue=f"{blockchain.name.lower()}_queue",  # یا صف پیش‌فرض
        task_id=task_id
    )

def kill_blockchain_sync(blockchain):
    task_id = f"blockchain_sync_{blockchain.name.lower()}"
    app.control.revoke(task_id, terminate=True)

def is_task_active(task_id: str) -> bool:
    i = app.control.inspect()

    # سه وضعیت اصلی که ممکنه تسک توش باشه
    active = i.active() or {}
    reserved = i.reserved() or {}
    scheduled = i.scheduled() or {}

    for task_list in [active, reserved, scheduled]:
        for worker, tasks in task_list.items():
            for task in tasks:
                if task.get("id") == task_id:
                    return True
    return False
