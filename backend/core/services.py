from datetime import datetime, time, timedelta

from django.utils import timezone

from goals.models import Goal
from habits.models import Habit, HabitLog
from progression.models import Quest
from tasks.models import Task


DAY_LABELS = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]


def weekly_review(user, week_start):
    week_end = week_start + timedelta(days=7)
    start_at = timezone.make_aware(datetime.combine(week_start, time.min))
    end_at = timezone.make_aware(datetime.combine(week_end, time.min))
    days = [week_start + timedelta(days=offset) for offset in range(7)]

    completed_tasks = list(
        Task.objects.filter(
            user=user,
            status=Task.Status.COMPLETED,
            completed_at__gte=start_at,
            completed_at__lt=end_at,
        ).values_list("completed_at", flat=True)
    )
    completed_by_day = {day: 0 for day in days}
    for completed_at in completed_tasks:
        day = timezone.localtime(completed_at).date()
        if day in completed_by_day:
            completed_by_day[day] += 1

    active_habits = list(Habit.objects.filter(user=user, is_active=True))
    habit_logs = list(
        HabitLog.objects.filter(
            habit__user=user,
            habit__is_active=True,
            date__gte=week_start,
            date__lt=week_end,
        ).values_list("habit_id", "date")
    )
    daily_habit_ids = {
        habit.pk for habit in active_habits if habit.frequency == Habit.Frequency.DAILY
    }
    weekly_habit_ids = {
        habit.pk for habit in active_habits if habit.frequency == Habit.Frequency.WEEKLY
    }
    daily_logs_by_day = {day: 0 for day in days}
    weekly_completed_ids = set()
    for habit_id, log_date in habit_logs:
        if habit_id in daily_habit_ids:
            daily_logs_by_day[log_date] += 1
        elif habit_id in weekly_habit_ids:
            weekly_completed_ids.add(habit_id)

    habit_target = len(daily_habit_ids) * 7 + len(weekly_habit_ids)
    habit_completed = sum(daily_logs_by_day.values()) + len(weekly_completed_ids)
    habit_percentage = (
        round(habit_completed * 100 / habit_target) if habit_target else 0
    )

    weekly_quests = list(
        Quest.objects.filter(
            user=user,
            completed_at__gte=start_at,
            completed_at__lt=end_at,
        ).values_list("completed_at", "xp_reward")
    )
    xp_by_day = {day: 0 for day in days}
    for completed_at, reward in weekly_quests:
        day = timezone.localtime(completed_at).date()
        if day in xp_by_day:
            xp_by_day[day] += reward
    xp_cumulative = []
    cumulative = 0
    for day in days:
        cumulative += xp_by_day[day]
        xp_cumulative.append(cumulative)

    pending_count = Task.objects.filter(user=user).exclude(
        status=Task.Status.COMPLETED
    ).count()
    overdue_count = Task.objects.filter(
        user=user,
        due_at__lt=timezone.now(),
    ).exclude(status=Task.Status.COMPLETED).count()
    goals = Goal.objects.filter(user=user, is_active=True).prefetch_related("milestones")

    return {
        "week_start": week_start,
        "week_end": week_end - timedelta(days=1),
        "completed_task_count": len(completed_tasks),
        "pending_task_count": pending_count,
        "overdue_task_count": overdue_count,
        "habit_percentage": habit_percentage,
        "habit_completed": habit_completed,
        "habit_target": habit_target,
        "goals": [
            {"goal": goal, "progress": goal.progress_percentage} for goal in goals
        ],
        "xp_earned": sum(reward for _, reward in weekly_quests),
        "chart_data": {
            "labels": DAY_LABELS,
            "tasks": [completed_by_day[day] for day in days],
            "habits": [
                round(daily_logs_by_day[day] * 100 / len(daily_habit_ids))
                if daily_habit_ids
                else 0
                for day in days
            ],
            "xp": xp_cumulative,
        },
    }
