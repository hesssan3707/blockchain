from django.urls import path
from blockchain.views import (UpdateBlockchainView,ToggleBlockchainStatusView,ToggleAllBlockchainsStatusView)

urlpatterns = [
    path("", UpdateBlockchainView.as_view()),
    path("toggle/", ToggleBlockchainStatusView.as_view()),
    path("toggle-all/", ToggleAllBlockchainsStatusView.as_view()),
]
