from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Goal, Milestone


class GoalAndMilestoneTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="student", password="pass")
        self.other_user = get_user_model().objects.create_user(username="other", password="pass")
        self.goal = Goal.objects.create(user=self.user, title="Belajar Django")
        self.client.force_login(self.user)

    def test_progress_is_derived_from_completed_milestones(self):
        Milestone.objects.create(goal=self.goal, title="Model", is_completed=True)
        Milestone.objects.create(goal=self.goal, title="View", is_completed=False)

        self.assertEqual(self.goal.progress_percentage, 50)

    def test_milestone_creation_and_goal_access_are_user_scoped(self):
        response = self.client.post(
            reverse("goals:milestone_create", args=[self.goal.pk]),
            {
                "title": "Tulis test",
                "description": "",
                "due_date": date.today().isoformat(),
                "is_completed": "",
            },
        )
        self.assertRedirects(response, reverse("goals:goal_detail", args=[self.goal.pk]))
        self.assertTrue(Milestone.objects.filter(goal=self.goal, title="Tulis test").exists())

        foreign_goal = Goal.objects.create(user=self.other_user, title="Privat")
        response = self.client.get(reverse("goals:goal_detail", args=[foreign_goal.pk]))
        self.assertEqual(response.status_code, 404)
