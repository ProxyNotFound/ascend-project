from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from habits.models import HabitLog
from tasks.models import Task

from .models import Quest, UserProgress


def quest_progress(quest):
    if quest.is_completed:
        return quest.target_count if quest.target_type != Quest.TargetType.MANUAL else 1
    if quest.target_type == Quest.TargetType.MANUAL:
        return 0

    start = timezone.make_aware(datetime.combine(quest.period_start, time.min))
    period_days = 1 if quest.frequency == Quest.Frequency.DAILY else 7
    end = start + timedelta(days=period_days)

    if quest.target_type == Quest.TargetType.TASKS:
        return Task.objects.filter(
            user=quest.user,
            status=Task.Status.COMPLETED,
            completed_at__gte=start,
            completed_at__lt=end,
        ).count()

    if quest.target_type == Quest.TargetType.HABITS:
        return HabitLog.objects.filter(
            habit__user=quest.user,
            date__gte=quest.period_start,
            date__lt=quest.period_start + timedelta(days=period_days),
        ).count()

    return 0


@transaction.atomic
def complete_quest(user, quest_id):
    get_user_model().objects.select_for_update().get(pk=user.pk)
    quest = get_object_or_404(
        Quest.objects.select_for_update().filter(user=user),
        pk=quest_id,
    )
    if quest.completed_at:
        return quest, False
    if quest.target_type != Quest.TargetType.MANUAL and quest_progress(quest) < quest.target_count:
        raise ValidationError("Selesaikan target quest terlebih dahulu.")

    progress, _ = UserProgress.objects.get_or_create(user=user)
    progress.xp += quest.xp_reward
    progress.save(update_fields=["xp", "updated_at"])
    quest.completed_at = timezone.now()
    quest.save(update_fields=["completed_at"])
    return quest, True


def sync_user_quests(user):
    pending_quests = Quest.objects.filter(
        user=user,
        completed_at__isnull=True,
    ).exclude(target_type=Quest.TargetType.MANUAL)
    completed_count = 0

    for quest in pending_quests:
        if quest_progress(quest) >= quest.target_count:
            _, awarded = complete_quest(user, quest.pk)
            completed_count += int(awarded)

    return completed_count
