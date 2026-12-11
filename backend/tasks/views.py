from datetime import date, datetime, time
from uuid import UUID

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from progression.services import sync_user_quests

from .forms import FocusSessionStartForm, ScheduleForm, TaskForm
from .models import FocusSession, Schedule, Task
from .services import (
    cancel_focus_session,
    complete_focus_session,
    get_active_session,
    pause_focus_session,
    remaining_seconds,
    resume_focus_session,
    start_focus_session,
)


class UserTaskQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class TaskListView(UserTaskQuerysetMixin, ListView):
    model = Task
    template_name = "tasks/task_list.html"
    context_object_name = "tasks"

    def get_queryset(self):
        return super().get_queryset().select_related("course", "course__semester")


class UserFormMixin:
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class UserCreateMixin:
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class SyncTaskQuestsMixin:
    def form_valid(self, form):
        response = super().form_valid(form)
        completed_count = sync_user_quests(self.request.user)
        if completed_count:
            messages.success(
                self.request,
                f"{completed_count} quest otomatis selesai dan XP berhasil ditambahkan.",
            )
        return response


class TaskCreateView(
    LoginRequiredMixin,
    UserCreateMixin,
    UserFormMixin,
    SyncTaskQuestsMixin,
    CreateView,
):
    model = Task
    form_class = TaskForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("tasks:task_list")
    extra_context = {"page_title": "Tambah tugas", "submit_label": "Simpan tugas"}


class TaskUpdateView(UserTaskQuerysetMixin, UserFormMixin, SyncTaskQuestsMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("tasks:task_list")
    extra_context = {"page_title": "Ubah tugas", "submit_label": "Simpan perubahan"}


class TaskDeleteView(UserTaskQuerysetMixin, DeleteView):
    model = Task
    template_name = "shared/confirm_delete.html"
    success_url = reverse_lazy("tasks:task_list")
    extra_context = {"page_title": "Hapus tugas"}


class ScheduleListView(LoginRequiredMixin, ListView):
    model = Schedule
    template_name = "tasks/schedule_list.html"
    context_object_name = "schedules"

    def get_queryset(self):
        return Schedule.objects.filter(user=self.request.user).select_related(
            "course", "course__semester"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["calendar_events_url"] = reverse_lazy("tasks:schedule_events")
        return context


class ScheduleCreateView(LoginRequiredMixin, UserCreateMixin, UserFormMixin, CreateView):
    model = Schedule
    form_class = ScheduleForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("tasks:schedule_list")
    extra_context = {"page_title": "Tambah jadwal", "submit_label": "Simpan jadwal"}

    def get_initial(self):
        initial = super().get_initial()
        requested_date = self.request.GET.get("date")
        try:
            if requested_date:
                initial["event_date"] = date.fromisoformat(requested_date)
        except ValueError:
            messages.warning(self.request, "Tanggal dari kalender tidak valid.")
        return initial


class ScheduleUpdateView(LoginRequiredMixin, UserFormMixin, UpdateView):
    model = Schedule
    form_class = ScheduleForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("tasks:schedule_list")
    extra_context = {"page_title": "Ubah jadwal", "submit_label": "Simpan perubahan"}

    def get_queryset(self):
        return Schedule.objects.filter(user=self.request.user)


class ScheduleDeleteView(LoginRequiredMixin, DeleteView):
    model = Schedule
    template_name = "shared/confirm_delete.html"
    success_url = reverse_lazy("tasks:schedule_list")
    extra_context = {"page_title": "Hapus jadwal"}

    def get_queryset(self):
        return Schedule.objects.filter(user=self.request.user)


@login_required
@require_GET
def schedule_events(request):
    try:
        start = date.fromisoformat(request.GET["start"][:10])
        end = date.fromisoformat(request.GET["end"][:10])
    except (KeyError, ValueError):
        return JsonResponse({"error": "Rentang kalender tidak valid."}, status=400)

    events = []
    schedules = Schedule.objects.filter(
        user=request.user,
        event_date__gte=start,
        event_date__lt=end,
    ).select_related("course")
    for schedule in schedules:
        event = {
            "id": f"schedule-{schedule.pk}",
            "title": schedule.title,
            "start": f"{schedule.event_date.isoformat()}T{schedule.start_time.isoformat()}",
            "end": f"{schedule.event_date.isoformat()}T{schedule.end_time.isoformat()}",
            "url": reverse("tasks:schedule_update", kwargs={"pk": schedule.pk}),
            "backgroundColor": "#A855F7" if schedule.category == Schedule.Category.ACADEMIC else "#6366F1",
            "extendedProps": {
                "type": "Jadwal",
                "category": schedule.get_category_display(),
                "location": schedule.location,
                "course": schedule.course.code if schedule.course else "",
            },
        }
        events.append(event)

    task_start = timezone.make_aware(datetime.combine(start, time.min))
    task_end = timezone.make_aware(datetime.combine(end, time.min))
    tasks = Task.objects.filter(
        user=request.user,
        due_at__gte=task_start,
        due_at__lt=task_end,
    ).exclude(status=Task.Status.COMPLETED)
    for task in tasks:
        events.append(
            {
                "id": f"task-{task.pk}",
                "title": f"Tenggat: {task.title}",
                "start": task.due_at.isoformat(),
                "url": reverse("tasks:task_update", kwargs={"pk": task.pk}),
                "allDay": False,
                "backgroundColor": "#F59E0B",
                "extendedProps": {
                    "type": "Tenggat tugas",
                    "category": task.get_category_display(),
                    "location": "",
                    "course": task.course.code if task.course else "",
                },
            }
        )
    return JsonResponse(events, safe=False)


@login_required
def focus_timer(request):
    sessions = FocusSession.objects.filter(user=request.user).select_related("task")[:20]
    total_minutes = (
        FocusSession.objects.filter(
            user=request.user,
            status=FocusSession.Status.COMPLETED,
            session_type=FocusSession.SessionType.FOCUS,
        ).aggregate(total=Sum("duration_minutes"))["total"]
        or 0
    )
    return render(
        request,
        "tasks/focus_timer.html",
        {
            "tasks": Task.objects.filter(user=request.user).exclude(
                status=Task.Status.COMPLETED
            ),
            "sessions": sessions,
            "total_focus_minutes": total_minutes,
            "session_form": FocusSessionStartForm(user=request.user),
        },
    )


def _session_state(session):
    return {
        "id": session.pk,
        "status": session.status,
        "session_type": session.session_type,
        "duration_minutes": session.duration_minutes,
        "remaining_seconds": remaining_seconds(session),
        "task": session.task.title if session.task_id else "",
    }


@login_required
@require_GET
def focus_session_state(request):
    try:
        token = UUID(request.GET["token"])
    except (KeyError, ValueError):
        return JsonResponse({"error": "Token sesi tidak valid."}, status=400)
    session = get_active_session(request.user, token)
    return JsonResponse({"session": _session_state(session) if session else None})


@login_required
@require_POST
def focus_session_start(request):
    form = FocusSessionStartForm(request.POST, user=request.user)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
    try:
        session, created = start_focus_session(
            user=request.user,
            client_token=form.cleaned_data["client_token"],
            session_type=form.cleaned_data["session_type"],
            duration_minutes=form.cleaned_data["duration_minutes"],
            task=form.cleaned_data["task"],
        )
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=409)
    return JsonResponse(
        {"session": _session_state(session), "created": created},
        status=201 if created else 200,
    )


@login_required
@require_POST
def focus_session_action(request, session_id, action):
    actions = {
        "pause": pause_focus_session,
        "resume": resume_focus_session,
        "cancel": cancel_focus_session,
        "complete": complete_focus_session,
    }
    service = actions.get(action)
    if service is None:
        return JsonResponse({"error": "Aksi timer tidak dikenal."}, status=404)
    try:
        session, changed = service(request.user, session_id)
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=400)
    except Http404:
        return JsonResponse({"error": "Sesi fokus tidak ditemukan."}, status=404)

    return JsonResponse({"session": _session_state(session), "changed": changed})
