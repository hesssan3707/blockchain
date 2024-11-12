from django.urls import path
from .views import ProviderView

urlpatterns = [path("", ProviderView.as_view())]
