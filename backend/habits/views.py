from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from progression.services import sync_user_quests

from .forms import HabitForm
from .models import Habit, HabitLog
from .services import get_habit_metrics, get_habit_month_calendar


class HabitQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class HabitListView(HabitQuerysetMixin, ListView):
    model = Habit
    template_name = "habits/habit_list.html"
    context_object_name = "habits"

    def get_queryset(self):
        return super().get_queryset().prefetch_related("logs")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["habit_rows"] = [
            {"habit": habit, "metrics": get_habit_metrics(habit)}
            for habit in context["habits"]
        ]
        return context


class HabitDetailView(HabitQuerysetMixin, DetailView):
    model = Habit
    template_name = "habits/habit_detail.html"
    context_object_name = "habit"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["metrics"] = get_habit_metrics(self.object)
        context["logs"] = self.object.logs.all()[:30]
        today = timezone.localdate()
        context["today"] = today
        context["weekdays"] = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
        try:
            month_start = date.fromisoformat(
                f"{self.request.GET.get('month', today.strftime('%Y-%m'))}-01"
            )
        except ValueError:
            month_start = today.replace(day=1)
            messages.warning(self.request, "Bulan yang diminta tidak valid.")
        context["calendar_data"] = get_habit_month_calendar(
            self.object,
            month_start,
            today,
        )
        context["previous_month"] = (
            date(month_start.year - 1, 12, 1)
            if month_start.month == 1
            else date(month_start.year, month_start.month - 1, 1)
        )
        context["next_month"] = (
            date(month_start.year + 1, 1, 1)
            if month_start.month == 12
            else date(month_start.year, month_start.month + 1, 1)
        )
        return context


class HabitCreateView(LoginRequiredMixin, CreateView):
    model = Habit
    form_class = HabitForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("habits:habit_list")
    extra_context = {"page_title": "Tambah kebiasaan", "submit_label": "Simpan kebiasaan"}

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class HabitUpdateView(HabitQuerysetMixin, UpdateView):
    model = Habit
    form_class = HabitForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("habits:habit_list")
    extra_context = {"page_title": "Ubah kebiasaan", "submit_label": "Simpan perubahan"}


class HabitDeleteView(HabitQuerysetMixin, DeleteView):
    model = Habit
    template_name = "shared/confirm_delete.html"
    success_url = reverse_lazy("habits:habit_list")
    extra_context = {"page_title": "Hapus kebiasaan"}


@login_required
@require_POST
def check_in(request, pk):
    habit = get_object_or_404(Habit, pk=pk, user=request.user, is_active=True)
    _, created = HabitLog.objects.get_or_create(
        habit=habit,
        date=timezone.localdate(),
    )
    if created:
        messages.success(request, "Check-in kebiasaan berhasil dicatat.")
    else:
        messages.info(request, "Kebiasaan ini sudah dicatat untuk hari ini.")
    completed_quests = sync_user_quests(request.user)
    if completed_quests:
        messages.success(
            request,
            f"{completed_quests} quest otomatis selesai dan XP berhasil ditambahkan.",
        )
    return redirect("habits:habit_detail", pk=habit.pk)
