from django.urls import path
from wallet.views import (
    TransactionView,
    TransactionListView,
    WalletAddressView,
    BalanceView,
    SwapView,
    UpdateSettingView,
)


urlpatterns = [
    path("balance", BalanceView.as_view()),
    path("wallet_address", WalletAddressView.as_view()),
    path("transaction", TransactionView.as_view()),
    path("transaction_list", TransactionListView.as_view()),
    path("swap", SwapView.as_view()),
    path("settings", UpdateSettingView.as_view()),
]
