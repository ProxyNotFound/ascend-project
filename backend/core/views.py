from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone

from academics.models import Semester
from academics.services import calculate_cumulative_gpa, calculate_semester_gpa
from goals.models import Goal
from habits.models import Habit
from habits.services import get_habit_metrics
from progression.models import Quest, UserProgress
from progression.services import sync_user_quests
from tasks.models import Schedule, Task
from .services import weekly_review


def landing(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return render(request, "core/landing.html")


@login_required
def dashboard(request):
    today = timezone.localdate()
    try:
        selected_day = date.fromisoformat(request.GET.get("week", today.isoformat()))
    except ValueError:
        selected_day = today
        messages.warning(request, "Tanggal minggu tidak valid; minggu ini ditampilkan.")
    week_start = selected_day - timedelta(days=selected_day.weekday())
    completed_quests = sync_user_quests(request.user)
    if completed_quests:
        messages.success(
            request,
            f"{completed_quests} quest otomatis selesai dan XP berhasil ditambahkan.",
        )
    current_semester = Semester.objects.filter(user=request.user, is_current=True).first()
    habits = Habit.objects.filter(user=request.user, is_active=True)
    habit_rows = [
        {"habit": habit, "metrics": get_habit_metrics(habit, today)}
        for habit in habits
    ]
    completed_habits = sum(
        row["metrics"]["completed_this_period"] for row in habit_rows
    )
    goals = Goal.objects.filter(user=request.user, is_active=True).prefetch_related("milestones")
    goal_rows = [
        {"goal": goal, "progress": goal.progress_percentage}
        for goal in goals
    ]

    progress, _ = UserProgress.objects.get_or_create(user=request.user)
    context = {
        "today": today,
        "current_semester": current_semester,
        "semester_gpa": calculate_semester_gpa(current_semester) if current_semester else None,
        "cumulative_gpa": calculate_cumulative_gpa(request.user),
        "upcoming_tasks": Task.objects.filter(user=request.user)
        .exclude(status=Task.Status.COMPLETED)
        .filter(due_at__gte=timezone.now())
        .order_by("due_at")[:5],
        "today_schedule": Schedule.objects.filter(
            user=request.user, event_date=today
        ).select_related("course"),
        "habit_rows": habit_rows,
        "completed_habits": completed_habits,
        "active_habit_count": len(habit_rows),
        "goal_rows": goal_rows,
        "progress": progress,
        "weekly_review": weekly_review(request.user, week_start),
        "previous_week": week_start - timedelta(days=7),
        "next_week": week_start + timedelta(days=7),
        "quests": Quest.objects.filter(user=request.user)
        .filter(
            Q(frequency=Quest.Frequency.DAILY, period_start=today)
            | Q(
                frequency=Quest.Frequency.WEEKLY,
                period_start__gte=week_start,
                period_start__lt=week_start + timedelta(days=7),
            )
        )
        .order_by("completed_at", "frequency", "title"),
    }
    return render(request, "core/dashboard.html", context)
