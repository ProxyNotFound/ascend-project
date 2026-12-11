from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import QuestForm
from .models import Quest, UserProgress
from .services import complete_quest, quest_progress, sync_user_quests


class QuestQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class ProgressionView(LoginRequiredMixin, ListView):
    model = Quest
    template_name = "progression/overview.html"
    context_object_name = "quests"

    def get_queryset(self):
        completed_count = sync_user_quests(self.request.user)
        if completed_count:
            messages.success(
                self.request,
                f"{completed_count} quest otomatis selesai dan XP berhasil ditambahkan.",
            )
        return super().get_queryset().filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["progress"] = UserProgress.objects.get_or_create(user=self.request.user)[0]
        rows = []
        for quest in context["quests"]:
            current_progress = quest_progress(quest)
            rows.append(
                {
                    "quest": quest,
                    "progress": min(current_progress, quest.target_count),
                    "can_complete": (
                        quest.target_type == Quest.TargetType.MANUAL
                        or current_progress >= quest.target_count
                    ),
                    "deadline": quest.period_start
                    if quest.frequency == Quest.Frequency.DAILY
                    else quest.period_start + timedelta(days=6),
                }
            )
        context["quest_rows"] = rows
        return context


class QuestCreateView(LoginRequiredMixin, CreateView):
    model = Quest
    form_class = QuestForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("progression:overview")
    extra_context = {"page_title": "Tambah quest", "submit_label": "Simpan quest"}

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class QuestUpdateView(QuestQuerysetMixin, UpdateView):
    model = Quest
    form_class = QuestForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("progression:overview")
    extra_context = {"page_title": "Ubah quest", "submit_label": "Simpan perubahan"}

    def get_queryset(self):
        return super().get_queryset().filter(completed_at__isnull=True)


class QuestDeleteView(QuestQuerysetMixin, DeleteView):
    model = Quest
    template_name = "shared/confirm_delete.html"
    success_url = reverse_lazy("progression:overview")
    extra_context = {"page_title": "Hapus quest"}


@login_required
@require_POST
def quest_complete(request, pk):
    try:
        _, awarded = complete_quest(request.user, pk)
    except ValidationError as error:
        messages.warning(request, error.messages[0])
        return redirect("progression:overview")
    if awarded:
        messages.success(request, "Quest selesai! XP berhasil ditambahkan.")
    else:
        messages.info(request, "Quest ini sudah pernah diselesaikan; XP tidak ditambahkan lagi.")
    return redirect("progression:overview")
