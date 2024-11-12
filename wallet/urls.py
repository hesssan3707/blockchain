from django.urls import path
from wallet.views import (
    TransactionView,
    TransactionListView,
    WalletAddressView,
    BalanceView,
)


urlpatterns = [
    path("balance", BalanceView.as_view()),
    path("wallet_address", WalletAddressView.as_view()),
    path("transaction", TransactionView.as_view()),
    path("transaction_list", TransactionListView.as_view()),
]
