from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from tasks.models import Task

from .models import Quest, UserProgress


class ProgressionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="student", password="pass")
        self.other_user = get_user_model().objects.create_user(username="other", password="pass")
        self.quest = Quest.objects.create(
            user=self.user,
            title="Selesaikan satu tugas",
            frequency=Quest.Frequency.DAILY,
            period_start="2026-03-10",
            xp_reward=35,
        )
        self.client.force_login(self.user)

    def test_quest_awards_xp_once_and_advances_level(self):
        url = reverse("progression:quest_complete", args=[self.quest.pk])
        self.client.post(url)
        self.client.post(url)

        progress = UserProgress.objects.get(user=self.user)
        self.assertEqual(progress.xp, 35)
        self.assertEqual(progress.level, 1)
        self.assertEqual(progress.xp_to_next_level, 65)

    def test_progress_level_formula_and_user_isolation(self):
        progress = UserProgress.objects.create(user=self.user, xp=225)
        self.assertEqual(progress.level, 3)
        self.assertEqual(progress.xp_in_current_level, 25)

        foreign_quest = Quest.objects.create(
            user=self.other_user,
            title="Private",
            frequency=Quest.Frequency.WEEKLY,
            period_start="2026-03-09",
        )
        response = self.client.post(
            reverse("progression:quest_complete", args=[foreign_quest.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(progress.xp, 225)

    def test_activity_quest_awards_xp_automatically_once(self):
        quest = Quest.objects.create(
            user=self.user,
            title="Selesaikan satu tugas",
            frequency=Quest.Frequency.DAILY,
            period_start=timezone.localdate(),
            target_type=Quest.TargetType.TASKS,
            target_count=1,
            xp_reward=20,
        )
        Task.objects.create(
            user=self.user,
            title="Tugas selesai",
            status=Task.Status.COMPLETED,
        )

        self.client.get(reverse("progression:overview"))
        self.client.get(reverse("progression:overview"))

        quest.refresh_from_db()
        self.assertIsNotNone(quest.completed_at)
        self.assertEqual(UserProgress.objects.get(user=self.user).xp, 20)

    def test_completing_task_triggers_task_quest_immediately(self):
        quest = Quest.objects.create(
            user=self.user,
            title="Selesaikan tugas",
            frequency=Quest.Frequency.DAILY,
            period_start=timezone.localdate(),
            target_type=Quest.TargetType.TASKS,
            target_count=1,
            xp_reward=15,
        )
        task = Task.objects.create(user=self.user, title="Belum selesai")

        response = self.client.post(
            reverse("tasks:task_update", args=[task.pk]),
            {
                "title": task.title,
                "description": "",
                "category": Task.Category.PERSONAL,
                "course": "",
                "priority": Task.Priority.MEDIUM,
                "status": Task.Status.COMPLETED,
                "due_at": "",
            },
        )

        self.assertEqual(response.status_code, 302)
        quest.refresh_from_db()
        self.assertIsNotNone(quest.completed_at)
        self.assertEqual(UserProgress.objects.get(user=self.user).xp, 15)
