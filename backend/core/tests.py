from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from academics.models import Semester
from habits.models import Habit, HabitLog
from progression.models import Quest
from tasks.models import Task
from .services import weekly_review


class DashboardTests(TestCase):
    def test_dashboard_requires_login_and_displays_only_user_data(self):
        response = self.client.get(reverse("core:dashboard"))
        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('core:dashboard')}",
        )

        user = get_user_model().objects.create_user(username="student", password="pass")
        other_user = get_user_model().objects.create_user(username="other", password="pass")
        Semester.objects.create(
            user=user,
            term=Semester.Term.ODD,
            academic_year="2025/2026",
            start_date=date(2025, 8, 1),
            end_date=date(2025, 12, 31),
            is_current=True,
        )
        Task.objects.create(
            user=user,
            title="Tugas pribadi",
            due_at=timezone.make_aware(
                datetime.combine(timezone.localdate() + timedelta(days=1), time(12)),
                timezone.get_current_timezone(),
            ),
        )
        Task.objects.create(user=other_user, title="Tugas rahasia")
        self.client.force_login(user)

        response = self.client.get(reverse("core:dashboard"))
        self.assertContains(response, "Tugas pribadi")
        self.assertNotContains(response, "Tugas rahasia")

    def test_dashboard_includes_weekly_quest_started_during_current_week(self):
        user = get_user_model().objects.create_user(username="student", password="pass")
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        Quest.objects.create(
            user=user,
            title="Quest dimulai hari Rabu",
            frequency=Quest.Frequency.WEEKLY,
            period_start=week_start + timedelta(days=2),
        )
        self.client.force_login(user)

        response = self.client.get(reverse("core:dashboard"))

        self.assertContains(response, "Quest dimulai hari Rabu")

    def test_weekly_review_aggregates_real_user_activity(self):
        user = get_user_model().objects.create_user(username="weekly", password="pass")
        other_user = get_user_model().objects.create_user(username="outside", password="pass")
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        completed_at = timezone.make_aware(
            datetime.combine(week_start + timedelta(days=1), time(12))
        )
        Task.objects.create(
            user=user,
            title="Selesai minggu ini",
            status=Task.Status.COMPLETED,
        )
        Task.objects.filter(user=user).update(completed_at=completed_at)
        Task.objects.create(
            user=user,
            title="Tertunda minggu ini",
            due_at=timezone.make_aware(
                datetime.combine(week_start + timedelta(days=2), time(12))
            ),
        )
        Task.objects.create(
            user=other_user,
            title="Tugas bukan milik user",
            status=Task.Status.COMPLETED,
            completed_at=completed_at,
        )
        habit = Habit.objects.create(user=user, name="Belajar harian")
        HabitLog.objects.create(habit=habit, date=week_start + timedelta(days=1))
        quest = Quest.objects.create(
            user=user,
            title="Quest mingguan selesai",
            frequency=Quest.Frequency.WEEKLY,
            period_start=week_start,
            xp_reward=40,
            completed_at=completed_at,
        )

        result = weekly_review(user, week_start)

        self.assertEqual(result["completed_task_count"], 1)
        self.assertEqual(result["pending_task_count"], 1)
        self.assertEqual(result["habit_percentage"], 14)
        self.assertEqual(result["xp_earned"], quest.xp_reward)
        self.assertEqual(result["chart_data"]["tasks"][1], 1)
