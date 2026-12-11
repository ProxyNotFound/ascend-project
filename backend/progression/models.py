from django.conf import settings
from django.db import models


class UserProgress(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="progress",
    )
    xp = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def level(self):
        return self.xp // 100 + 1

    @property
    def xp_in_current_level(self):
        return self.xp % 100

    @property
    def xp_to_next_level(self):
        return 100 - self.xp_in_current_level

    def __str__(self):
        return f"{self.user} - Level {self.level}"


class Quest(models.Model):
    class Frequency(models.TextChoices):
        DAILY = "daily", "Harian"
        WEEKLY = "weekly", "Mingguan"

    class TargetType(models.TextChoices):
        MANUAL = "manual", "Selesai manual"
        TASKS = "tasks", "Tugas selesai"
        HABITS = "habits", "Check-in kebiasaan"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quests",
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    frequency = models.CharField(max_length=10, choices=Frequency.choices)
    period_start = models.DateField()
    target_type = models.CharField(
        max_length=10,
        choices=TargetType.choices,
        default=TargetType.MANUAL,
    )
    target_count = models.PositiveSmallIntegerField(default=1)
    xp_reward = models.PositiveSmallIntegerField(default=25)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["completed_at", "period_start", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "frequency", "period_start", "title"],
                name="unique_quest_per_period",
            ),
            models.CheckConstraint(condition=models.Q(xp_reward__gt=0), name="quest_xp_reward_positive"),
            models.CheckConstraint(
                condition=models.Q(target_count__gt=0),
                name="quest_target_count_positive",
            ),
        ]

    @property
    def is_completed(self):
        return self.completed_at is not None

    def __str__(self):
        return self.title
