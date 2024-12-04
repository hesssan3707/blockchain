from django.contrib import admin
from .models.wallet import Wallet
from .models.wallet_balance import WalletBalance
from .models.transaction import Transaction
from .models.block_history import BlockHistory
from .models.setting import Setting
class WalletAdmin(admin.ModelAdmin):
    list_display = ("user", "blockchain", "public_key", "is_active")
    search_fields = ("user__username", "public_key", "blockchain__name")
    list_filter = ("blockchain", "is_active")
    ordering = ("user", "blockchain")


admin.site.register(Wallet, WalletAdmin)


admin.site.register(BlockHistory)
admin.site.register(Setting)


class WalletBalanceAdmin(admin.ModelAdmin):
    list_display = ["currency", "wallet", "network_balance", "user_balance"]
    list_filter = ["currency", "wallet"]
    search_fields = [
        "currency__name",
        "wallet__name",
    ]


admin.site.register(WalletBalance, WalletBalanceAdmin)


class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "currency",
        "blockchain",
        "user",
        "transaction_hash",
        "value",
        "type",
        "status",
        "external_wallet",
    )
    fields = (
        "uuid",
        "user",
        "currency",
        "blockchain",
        "wallet",
        "transaction_hash",
        "value",
        "type",
        "status",
        "external_wallet",
        "description",
    )
    readonly_fields = (
        "uuid",
    )  # Mark 'uuid' as read-only if you don't want to edit it in forms


admin.site.register(Transaction, TransactionAdmin)
