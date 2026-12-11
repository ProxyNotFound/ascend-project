from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from progression.models import UserProgress


class RegistrationAndAuthenticationTests(TestCase):
    def test_registration_creates_hashed_password_and_progress(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "student",
                "email": "student@example.com",
                "first_name": "Ayu",
                "last_name": "Putri",
                "password1": "Strong-test-password-2026!",
                "password2": "Strong-test-password-2026!",
            },
        )

        self.assertRedirects(response, reverse("core:dashboard"))
        user = get_user_model().objects.get(username="student")
        self.assertTrue(user.check_password("Strong-test-password-2026!"))
        self.assertTrue(UserProgress.objects.filter(user=user).exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_login_and_post_logout(self):
        user = get_user_model().objects.create_user(
            username="student",
            password="Strong-test-password-2026!",
        )

        response = self.client.post(
            reverse("accounts:login"),
            {"username": user.username, "password": "Strong-test-password-2026!"},
        )
        self.assertRedirects(response, reverse("core:dashboard"))

        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("core:landing"))
        self.assertNotIn("_auth_user_id", self.client.session)
