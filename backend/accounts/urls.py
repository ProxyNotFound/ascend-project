from django.urls import path

from .views import AccountLoginView, AccountLogoutView, AccountSettingsView, RegistrationView

app_name = "accounts"

urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path("login/", AccountLoginView.as_view(), name="login"),
    path("logout/", AccountLogoutView.as_view(), name="logout"),
    path("settings/", AccountSettingsView.as_view(), name="settings"),
]
