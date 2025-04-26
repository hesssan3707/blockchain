from django.urls import path
from blockchain.views import (
    UpdateBlockchainView,
)

urlpatterns = [
    path("", UpdateBlockchainView.as_view()),
]
