from uuid import uuid4

from django import forms
from django.utils import timezone

from academics.models import Course

from .models import FocusSession, Schedule, Task


class UserCourseFormMixin:
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and not self.instance.pk:
            self.instance.user = user
        self.fields["course"].queryset = Course.objects.filter(semester__user=user)


class TaskForm(UserCourseFormMixin, forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "category", "course", "priority", "status", "due_at"]
        widgets = {
            "due_at": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "description": forms.Textarea(attrs={"rows": 4}),
        }


class ScheduleForm(UserCourseFormMixin, forms.ModelForm):
    class Meta:
        model = Schedule
        fields = [
            "title",
            "category",
            "course",
            "event_date",
            "start_time",
            "end_time",
            "location",
        ]
        widgets = {
            "event_date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }


class FocusSessionStartForm(forms.ModelForm):
    class Meta:
        model = FocusSession
        fields = ["client_token", "session_type", "duration_minutes", "task"]
        widgets = {
            "client_token": forms.HiddenInput(),
            "duration_minutes": forms.NumberInput(attrs={"min": 1, "max": 180}),
        }
        labels = {
            "session_type": "Jenis sesi",
            "duration_minutes": "Durasi (menit)",
            "task": "Tugas terkait",
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["duration_minutes"].min_value = 1
        self.fields["duration_minutes"].max_value = 180
        self.fields["client_token"].initial = uuid4()
        self.fields["session_type"].initial = FocusSession.SessionType.FOCUS
        self.fields["duration_minutes"].initial = 25
        self.fields["task"].queryset = Task.objects.filter(user=user).exclude(
            status=Task.Status.COMPLETED
        )

    def save(self, commit=True):
        session = super().save(commit=False)
        session.user = self.user
        session.remaining_seconds = session.duration_minutes * 60
        session.last_started_at = timezone.now()
        if commit:
            session.save()
        return session
