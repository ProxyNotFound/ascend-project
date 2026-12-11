from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import FormView, UpdateView

from progression.models import UserProgress

from .forms import AccountSettingsForm, RegistrationForm


class RegistrationView(FormView):
    template_name = "accounts/register.html"
    form_class = RegistrationForm
    success_url = reverse_lazy("core:dashboard")

    @transaction.atomic
    def form_valid(self, form):
        user = form.save()
        UserProgress.objects.create(user=user)
        login(self.request, user)
        messages.success(self.request, "Akun ASCEND berhasil dibuat.")
        return super().form_valid(form)


class AccountLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class AccountLogoutView(LogoutView):
    next_page = reverse_lazy("core:landing")


class AccountSettingsView(LoginRequiredMixin, UpdateView):
    form_class = AccountSettingsForm
    template_name = "accounts/settings.html"
    success_url = reverse_lazy("accounts:settings")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, "Pengaturan akun berhasil diperbarui.")
        return super().form_valid(form)
