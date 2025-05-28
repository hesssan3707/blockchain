from django.urls import path
from blockchain.views import (GetBlockchainView,ToggleBlockchainStatusView,ToggleAllBlockchainsStatusView)

urlpatterns = [
    path("", GetBlockchainView.as_view()),
    path("toggle/", ToggleBlockchainStatusView.as_view()),
    path("toggle-all/", ToggleAllBlockchainsStatusView.as_view()),
]
