from django.conf import settings
from django.db import models


class Goal(models.Model):
    class Category(models.TextChoices):
        ACADEMIC = "academic", "Akademik"
        PERSONAL = "personal", "Personal"
        CAREER = "career", "Karier"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="goals",
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.PERSONAL)
    target_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["is_active", "target_date", "title"]

    @property
    def progress_percentage(self):
        total = self.milestones.count()
        if total == 0:
            return 0
        completed = self.milestones.filter(is_completed=True).count()
        return round(completed * 100 / total)

    def __str__(self):
        return self.title


class Milestone(models.Model):
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["is_completed", "due_date", "title"]

    def __str__(self):
        return self.title
