# currency/urls.py
from django.urls import path
from .views import (RegisterCurrencyView,UpdateCurrencyView,CurrencyListView, CurrencyDetailView,CurrencySyncView,ToggleCurrencyStatusView)

urlpatterns = [
    path("", RegisterCurrencyView.as_view()),
    path("sync/", CurrencySyncView.as_view()),
    path("toggle/", ToggleCurrencyStatusView.as_view()),
    path("", UpdateCurrencyView.as_view()),
    path("", CurrencyListView.as_view()),
    path("<str:symbol>/", CurrencyDetailView.as_view()),
]