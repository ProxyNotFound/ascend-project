from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import GoalForm, MilestoneForm
from .models import Goal, Milestone


class GoalQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class GoalListView(GoalQuerysetMixin, ListView):
    model = Goal
    template_name = "goals/goal_list.html"
    context_object_name = "goals"

    def get_queryset(self):
        return super().get_queryset().prefetch_related("milestones")


class GoalDetailView(GoalQuerysetMixin, DetailView):
    model = Goal
    template_name = "goals/goal_detail.html"
    context_object_name = "goal"


class GoalCreateView(LoginRequiredMixin, CreateView):
    model = Goal
    form_class = GoalForm
    template_name = "shared/form.html"
    extra_context = {"page_title": "Tambah tujuan", "submit_label": "Simpan tujuan"}

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("goals:goal_detail", kwargs={"pk": self.object.pk})


class GoalUpdateView(GoalQuerysetMixin, UpdateView):
    model = Goal
    form_class = GoalForm
    template_name = "shared/form.html"
    extra_context = {"page_title": "Ubah tujuan", "submit_label": "Simpan perubahan"}

    def get_success_url(self):
        return reverse("goals:goal_detail", kwargs={"pk": self.object.pk})


class GoalDeleteView(GoalQuerysetMixin, DeleteView):
    model = Goal
    template_name = "shared/confirm_delete.html"
    success_url = reverse_lazy("goals:goal_list")
    extra_context = {"page_title": "Hapus tujuan"}


class MilestoneQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(goal__user=self.request.user)


class MilestoneCreateView(LoginRequiredMixin, CreateView):
    model = Milestone
    form_class = MilestoneForm
    template_name = "shared/form.html"
    extra_context = {"page_title": "Tambah milestone", "submit_label": "Simpan milestone"}

    def dispatch(self, request, *args, **kwargs):
        self.goal = get_object_or_404(Goal, pk=kwargs["goal_pk"], user=request.user)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.goal = self.goal
        form.instance.completed_at = timezone.now() if form.cleaned_data["is_completed"] else None
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("goals:goal_detail", kwargs={"pk": self.goal.pk})


class MilestoneUpdateView(MilestoneQuerysetMixin, UpdateView):
    model = Milestone
    form_class = MilestoneForm
    template_name = "shared/form.html"
    extra_context = {"page_title": "Ubah milestone", "submit_label": "Simpan perubahan"}

    def form_valid(self, form):
        form.instance.completed_at = timezone.now() if form.cleaned_data["is_completed"] else None
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("goals:goal_detail", kwargs={"pk": self.object.goal_id})


class MilestoneDeleteView(MilestoneQuerysetMixin, DeleteView):
    model = Milestone
    template_name = "shared/confirm_delete.html"
    extra_context = {"page_title": "Hapus milestone"}

    def get_success_url(self):
        return reverse("goals:goal_detail", kwargs={"pk": self.object.goal_id})
