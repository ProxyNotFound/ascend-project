from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Course, Semester
from .services import calculate_cumulative_gpa, calculate_semester_gpa, simulate_gpa


class AcademicManagementTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="student", password="pass")
        self.other_user = get_user_model().objects.create_user(username="other", password="pass")
        self.semester = Semester.objects.create(
            user=self.user,
            term=Semester.Term.ODD,
            academic_year="2025/2026",
            start_date=date(2025, 8, 1),
            end_date=date(2025, 12, 31),
            is_current=True,
        )
        self.client.force_login(self.user)

    def test_weighted_semester_and_cumulative_gpa_use_credits(self):
        Course.objects.create(
            semester=self.semester, code="IF301", name="Algoritma", credits=3, grade="A"
        )
        Course.objects.create(
            semester=self.semester, code="IF302", name="Basis Data", credits=1, grade="C"
        )

        self.assertEqual(calculate_semester_gpa(self.semester), Decimal("3.50"))
        self.assertEqual(calculate_cumulative_gpa(self.user), Decimal("3.50"))
        self.assertIsNone(calculate_cumulative_gpa(self.other_user))

    def test_gpa_simulation_overrides_selected_grades_without_saving_them(self):
        completed_course = Course.objects.create(
            semester=self.semester,
            code="IF301",
            name="Algoritma",
            credits=3,
            grade="B",
        )
        planned_course = Course.objects.create(
            semester=self.semester,
            code="IF302",
            name="Basis Data",
            credits=1,
        )

        result = simulate_gpa(
            self.user,
            {completed_course.pk: "A", planned_course.pk: "A"},
            Decimal("3.5"),
        )

        self.assertEqual(result["actual_gpa"], Decimal("3.00"))
        self.assertEqual(result["simulated_gpa"], Decimal("4.00"))
        self.assertEqual(result["required_average"], Decimal("3.50"))
        completed_course.refresh_from_db()
        self.assertEqual(completed_course.grade, "B")

    def test_gpa_simulator_page_is_available_to_authenticated_user(self):
        response = self.client.get(reverse("academics:overview"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "gpa-simulator")

    def test_course_list_and_create_form_are_scoped_to_user(self):
        other_semester = Semester.objects.create(
            user=self.other_user,
            term=Semester.Term.EVEN,
            academic_year="2025/2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 6, 30),
        )
        response = self.client.get(reverse("academics:course_create"))
        self.assertNotContains(response, f'value="{other_semester.pk}"')

        response = self.client.post(
            reverse("academics:course_create"),
            {
                "semester": other_semester.pk,
                "code": "IF999",
                "name": "Tidak boleh",
                "credits": 3,
                "grade": "A",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Course.objects.filter(code="IF999").exists())

    def test_course_can_be_saved_when_an_owned_semester_exists(self):
        response = self.client.post(
            reverse("academics:course_create"),
            {
                "semester": self.semester.pk,
                "code": "IF303",
                "name": "Pemrograman Web",
                "credits": 3,
                "grade": "",
            },
        )

        self.assertRedirects(response, reverse("academics:course_list"))
        self.assertTrue(
            Course.objects.filter(
                semester=self.semester,
                code="IF303",
                name="Pemrograman Web",
                credits=3,
            ).exists()
        )

    def test_course_form_explains_semester_requirement_when_none_exist(self):
        user_without_semesters = get_user_model().objects.create_user(
            username="new_student",
            password="pass",
        )
        self.client.force_login(user_without_semesters)

        response = self.client.get(reverse("academics:course_create"))

        self.assertContains(response, "Buat semester terlebih dahulu")
        self.assertContains(response, reverse("academics:semester_create"))
        self.assertNotContains(response, 'name="code"')

    def test_semester_crud_and_other_users_record_is_hidden(self):
        response = self.client.get(reverse("academics:semester_list"))
        self.assertContains(response, "2025/2026")

        response = self.client.post(
            reverse("academics:semester_create"),
            {
                "term": "even",
                "academic_year": "2026/2027",
                "start_date": "2027-01-01",
                "end_date": "2027-06-30",
                "is_current": "",
            },
        )
        self.assertRedirects(response, reverse("academics:semester_list"))
        self.assertTrue(Semester.objects.filter(user=self.user, academic_year="2026/2027").exists())

        response = self.client.post(
            reverse("academics:semester_create"),
            {
                "term": "odd",
                "academic_year": "2027/2028",
                "start_date": "2027-08-01",
                "end_date": "2027-12-31",
                "is_current": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Semester.objects.filter(user=self.user, academic_year="2027/2028").exists())
