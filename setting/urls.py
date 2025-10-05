from django.urls import path
from setting.views import UpdateSettingView

urlpatterns = [
    path("", UpdateSettingView.as_view())
]
