# currency/urls.py
from django.urls import path
from .views import (RegisterCurrencyView,UpdateCurrencyView,CurrencyListView, CurrencyDetailView,CurrencySyncView,ToggleCurrencyStatusView)

urlpatterns = [
#    path("register/", RegisterCurrencyView.as_view()), // for future use
    path("sync/", CurrencySyncView.as_view()),
    path("toggle/", ToggleCurrencyStatusView.as_view()),
#     path("update/", UpdateCurrencyView.as_view()), // for future use
    path("", CurrencyListView.as_view()),
    path("<str:symbol>/", CurrencyDetailView.as_view()),
]