import calendar
from datetime import date, timedelta

from django.utils import timezone


def get_habit_metrics(habit, today=None):
    today = today or timezone.localdate()
    dates = set(
        habit.logs.filter(date__lte=today).values_list("date", flat=True)
    )

    if habit.frequency == habit.Frequency.DAILY:
        current_streak = today if today in dates else today - timedelta(days=1)
        streak = 0
        while current_streak in dates:
            streak += 1
            current_streak -= timedelta(days=1)
        period_dates = {today - timedelta(days=offset) for offset in range(30)}
        completion_percentage = round(
            len(dates.intersection(period_dates)) * 100 / len(period_dates)
        )
        completed_this_period = today in dates
        longest_streak = _longest_streak(dates, timedelta(days=1))
    else:
        current_week = today - timedelta(days=today.weekday())
        completed_weeks = {
            date - timedelta(days=date.weekday()) for date in dates
        }
        streak_week = (
            current_week
            if current_week in completed_weeks
            else current_week - timedelta(days=7)
        )
        streak = 0
        while streak_week in completed_weeks:
            streak += 1
            streak_week -= timedelta(days=7)
        last_four_weeks = {
            current_week - timedelta(days=7 * offset) for offset in range(4)
        }
        completion_percentage = round(
            len(completed_weeks.intersection(last_four_weeks)) * 25
        )
        completed_this_period = current_week in completed_weeks
        longest_streak = _longest_streak(completed_weeks, timedelta(days=7))

    return {
        "streak": streak,
        "longest_streak": longest_streak,
        "completion_percentage": completion_percentage,
        "completed_this_period": completed_this_period,
    }


def _longest_streak(periods, interval):
    longest = current = 0
    previous = None
    for period in sorted(periods):
        if previous is None or period - previous == interval:
            current += 1
        else:
            current = 1
        longest = max(longest, current)
        previous = period
    return longest


def get_habit_month_calendar(habit, month_start, today=None):
    today = today or timezone.localdate()
    month_days = calendar.monthrange(month_start.year, month_start.month)[1]
    month_end = date(month_start.year, month_start.month, month_days)
    calendar_start = month_start - timedelta(days=month_start.weekday())
    calendar_end = month_end + timedelta(days=6 - month_end.weekday())
    logs = set(
        habit.logs.filter(date__gte=calendar_start, date__lte=calendar_end)
        .values_list("date", flat=True)
    )
    cells = [None] * month_start.weekday()
    completed_periods = set()
    completed_count = 0
    expected_count = 0

    if habit.frequency == habit.Frequency.DAILY:
        period_end = min(today, month_end)
        expected_count = max((period_end - month_start).days + 1, 0)
        completed_count = sum(
            1 for log_date in logs if month_start <= log_date <= period_end
        )
        for day in range(1, month_days + 1):
            current = date(month_start.year, month_start.month, day)
            state = "complete" if current in logs else (
                "missed" if current < today else "upcoming"
            )
            cells.append({"date": current, "state": state})
    else:
        week_starts = []
        week = calendar_start
        while week <= month_end:
            week_starts.append(week)
            week += timedelta(days=7)
        completed_periods = {
            log_date - timedelta(days=log_date.weekday()) for log_date in logs
        }
        due_weeks = [week for week in week_starts if week <= today]
        expected_count = len(due_weeks)
        completed_count = sum(week in completed_periods for week in due_weeks)
        for day in range(1, month_days + 1):
            current = date(month_start.year, month_start.month, day)
            week_start = current - timedelta(days=current.weekday())
            week_end = week_start + timedelta(days=6)
            state = "complete" if week_start in completed_periods else (
                "missed" if week_end < today else "upcoming"
            )
            cells.append({"date": current, "state": state})

    while len(cells) % 7:
        cells.append(None)
    percentage = round(completed_count * 100 / expected_count) if expected_count else 0
    return {
        "month_start": month_start,
        "month_end": month_end,
        "cells": cells,
        "completed_count": completed_count,
        "expected_count": expected_count,
        "completion_percentage": percentage,
    }
