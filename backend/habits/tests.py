from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from progression.models import Quest, UserProgress

from .models import Habit, HabitLog
from .services import get_habit_metrics, get_habit_month_calendar


class HabitTrackingTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="student", password="pass")
        self.other_user = get_user_model().objects.create_user(username="other", password="pass")
        self.habit = Habit.objects.create(user=self.user, name="Membaca")
        self.client.force_login(self.user)

    def test_check_in_is_idempotent_for_today(self):
        url = reverse("habits:check_in", args=[self.habit.pk])
        first_response = self.client.post(url)
        second_response = self.client.post(url)

        self.assertRedirects(first_response, reverse("habits:habit_detail", args=[self.habit.pk]))
        self.assertRedirects(second_response, reverse("habits:habit_detail", args=[self.habit.pk]))
        self.assertEqual(self.habit.logs.count(), 1)

    def test_check_in_completes_habit_quest_and_rewards_xp_once(self):
        quest = Quest.objects.create(
            user=self.user,
            title="Check in habit",
            frequency=Quest.Frequency.DAILY,
            period_start=timezone.localdate(),
            target_type=Quest.TargetType.HABITS,
            target_count=1,
            xp_reward=10,
        )

        self.client.post(reverse("habits:check_in", args=[self.habit.pk]))
        self.client.post(reverse("habits:check_in", args=[self.habit.pk]))

        quest.refresh_from_db()
        self.assertIsNotNone(quest.completed_at)
        self.assertEqual(UserProgress.objects.get(user=self.user).xp, 10)

    def test_daily_streak_and_completion_percentage_use_real_logs(self):
        today = timezone.localdate()
        HabitLog.objects.create(habit=self.habit, date=today)
        HabitLog.objects.create(habit=self.habit, date=today - timedelta(days=1))

        metrics = get_habit_metrics(self.habit, today)
        self.assertEqual(metrics["streak"], 2)
        self.assertTrue(metrics["completed_this_period"])
        self.assertGreater(metrics["completion_percentage"], 0)
        self.assertEqual(metrics["longest_streak"], 2)

    def test_month_calendar_marks_completions_misses_and_calculates_rate(self):
        today = timezone.localdate()
        month_start = today.replace(day=1)
        first_past_day = month_start
        HabitLog.objects.create(habit=self.habit, date=first_past_day)

        calendar = get_habit_month_calendar(self.habit, month_start, today)

        self.assertEqual(calendar["completion_percentage"], round(100 / today.day))
        first_day_cell = next(
            cell for cell in calendar["cells"]
            if cell and cell["date"] == first_past_day
        )
        self.assertEqual(first_day_cell["state"], "complete")

        response = self.client.get(reverse("habits:habit_detail", args=[self.habit.pk]))
        self.assertContains(response, "Kalender kebiasaan")
        self.assertContains(response, "Streak terpanjang")

    def test_user_cannot_open_another_users_habit(self):
        foreign_habit = Habit.objects.create(user=self.other_user, name="Private")

        response = self.client.get(reverse("habits:habit_detail", args=[foreign_habit.pk]))
        self.assertEqual(response.status_code, 404)
