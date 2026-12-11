import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Task(models.Model):
    class Category(models.TextChoices):
        ACADEMIC = "academic", "Akademik"
        PERSONAL = "personal", "Personal"

    class Priority(models.TextChoices):
        LOW = "low", "Rendah"
        MEDIUM = "medium", "Sedang"
        HIGH = "high", "Tinggi"

    class Status(models.TextChoices):
        TODO = "todo", "Belum dikerjakan"
        IN_PROGRESS = "in_progress", "Sedang dikerjakan"
        COMPLETED = "completed", "Selesai"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    course = models.ForeignKey(
        "academics.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.PERSONAL)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.TODO)
    due_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["status", "due_at", "-created_at"]

    def clean(self):
        super().clean()
        if self.course_id and self.user_id and self.course.semester.user_id != self.user_id:
            raise ValidationError({"course": "Mata kuliah harus dimiliki oleh akun Anda."})

    def save(self, *args, **kwargs):
        previous_status = None
        if self.pk:
            previous_status = type(self).objects.filter(pk=self.pk).values_list(
                "status", flat=True
            ).first()

        completed_at_changed = False
        if self.status == self.Status.COMPLETED:
            if previous_status != self.Status.COMPLETED or not self.completed_at:
                self.completed_at = timezone.now()
                completed_at_changed = True
        else:
            if self.completed_at is not None:
                self.completed_at = None
                completed_at_changed = True

        update_fields = kwargs.get("update_fields")
        if update_fields is not None and completed_at_changed:
            kwargs["update_fields"] = set(update_fields) | {"completed_at"}

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Schedule(models.Model):
    class Category(models.TextChoices):
        ACADEMIC = "academic", "Akademik"
        PERSONAL = "personal", "Personal"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    course = models.ForeignKey(
        "academics.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="schedules",
    )
    title = models.CharField(max_length=160)
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.PERSONAL)
    event_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["event_date", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="schedule_end_after_start",
            )
        ]

    def clean(self):
        super().clean()
        if self.course_id and self.user_id and self.course.semester.user_id != self.user_id:
            raise ValidationError({"course": "Mata kuliah harus dimiliki oleh akun Anda."})
        if (
            self.user_id
            and self.event_date
            and self.start_time
            and self.end_time
            and self.end_time > self.start_time
        ):
            conflicts = Schedule.objects.filter(
                user_id=self.user_id,
                event_date=self.event_date,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            )
            if self.pk:
                conflicts = conflicts.exclude(pk=self.pk)
            conflict = conflicts.first()
            if conflict:
                raise ValidationError(
                    {
                        "start_time": (
                            f"Jadwal bertabrakan dengan {conflict.title} "
                            f"({conflict.start_time:%H:%M}–{conflict.end_time:%H:%M})."
                        )
                    }
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.event_date})"


class FocusSession(models.Model):
    class SessionType(models.TextChoices):
        FOCUS = "focus", "Fokus"
        SHORT_BREAK = "short_break", "Istirahat singkat"
        LONG_BREAK = "long_break", "Istirahat panjang"

    class Status(models.TextChoices):
        ACTIVE = "active", "Berjalan"
        PAUSED = "paused", "Dijeda"
        COMPLETED = "completed", "Selesai"
        CANCELLED = "cancelled", "Dibatalkan"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="focus_sessions",
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="focus_sessions",
    )
    client_token = models.UUIDField(default=uuid.uuid4)
    session_type = models.CharField(max_length=12, choices=SessionType.choices)
    duration_minutes = models.PositiveSmallIntegerField()
    remaining_seconds = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    started_at = models.DateTimeField(default=timezone.now)
    last_started_at = models.DateTimeField(null=True, blank=True)
    paused_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "client_token"],
                name="unique_focus_token_per_user",
            ),
            models.CheckConstraint(
                condition=models.Q(duration_minutes__gte=1, duration_minutes__lte=180),
                name="focus_duration_between_1_and_180",
            ),
            models.CheckConstraint(
                condition=models.Q(remaining_seconds__lte=10800),
                name="focus_remaining_seconds_max",
            ),
        ]

    def clean(self):
        super().clean()
        if self.task_id and self.user_id and self.task.user_id != self.user_id:
            raise ValidationError({"task": "Tugas harus dimiliki oleh akun Anda."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_session_type_display()} - {self.started_at:%Y-%m-%d %H:%M}"
