from datetime import date, time, timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from academics.models import Course, Semester
from .models import FocusSession, Schedule, Task
from .services import (
    complete_focus_session,
    pause_focus_session,
    resume_focus_session,
    start_focus_session,
)


class TaskAndScheduleTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="student", password="pass")
        self.other_user = get_user_model().objects.create_user(username="other", password="pass")
        self.semester = Semester.objects.create(
            user=self.user,
            term=Semester.Term.ODD,
            academic_year="2025/2026",
            start_date=date(2025, 8, 1),
            end_date=date(2025, 12, 31),
        )
        self.course = Course.objects.create(
            semester=self.semester, code="IF301", name="Algoritma", credits=3
        )
        self.client.force_login(self.user)

    def test_task_create_and_list_are_user_scoped(self):
        response = self.client.post(
            reverse("tasks:task_create"),
            {
                "title": "Baca materi",
                "description": "",
                "category": "academic",
                "course": self.course.pk,
                "priority": "high",
                "status": "todo",
                "due_at": "",
            },
        )
        self.assertRedirects(response, reverse("tasks:task_list"))
        task = Task.objects.get(title="Baca materi")
        self.assertEqual(task.user, self.user)

        foreign_task = Task.objects.create(user=self.other_user, title="Rahasia")
        response = self.client.get(reverse("tasks:task_list"))
        self.assertContains(response, "Baca materi")
        self.assertNotContains(response, "Rahasia")
        self.assertEqual(
            self.client.get(reverse("tasks:task_update", args=[foreign_task.pk])).status_code,
            404,
        )

    def test_task_rejects_course_owned_by_another_user(self):
        other_semester = Semester.objects.create(
            user=self.other_user,
            term=Semester.Term.EVEN,
            academic_year="2025/2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 6, 30),
        )
        foreign_course = Course.objects.create(
            semester=other_semester, code="IF999", name="Rahasia", credits=3
        )
        task = Task(user=self.user, title="Tidak valid", course=foreign_course)

        with self.assertRaises(ValidationError):
            task.save()

    def test_completion_timestamp_is_saved_when_using_update_fields(self):
        task = Task.objects.create(user=self.user, title="Selesaikan")
        task.status = Task.Status.COMPLETED
        task.save(update_fields=["status"])

        task.refresh_from_db()
        self.assertIsNotNone(task.completed_at)

    def test_schedule_validates_times_and_can_be_created(self):
        schedule = Schedule(
            user=self.user,
            title="Kuliah",
            event_date=date(2026, 3, 10),
            start_time=time(10, 0),
            end_time=time(9, 0),
        )
        with self.assertRaises(ValidationError):
            schedule.save()

        response = self.client.post(
            reverse("tasks:schedule_create"),
            {
                "title": "Kuliah Pagi",
                "category": "academic",
                "course": self.course.pk,
                "event_date": "2026-03-10",
                "start_time": "08:00",
                "end_time": "09:30",
                "location": "Ruang 2",
            },
        )
        self.assertRedirects(response, reverse("tasks:schedule_list"))
        self.assertTrue(Schedule.objects.filter(user=self.user, title="Kuliah Pagi").exists())

    def test_schedule_rejects_overlaps_but_allows_adjacent_events(self):
        Schedule.objects.create(
            user=self.user,
            title="Kuliah",
            event_date=date(2026, 3, 10),
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        response = self.client.post(
            reverse("tasks:schedule_create"),
            {
                "title": "Bentrok",
                "category": "personal",
                "course": "",
                "event_date": "2026-03-10",
                "start_time": "10:30",
                "end_time": "11:30",
                "location": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jadwal bertabrakan")
        self.assertFalse(Schedule.objects.filter(title="Bentrok").exists())

        adjacent = Schedule.objects.create(
            user=self.user,
            title="Setelah kuliah",
            event_date=date(2026, 3, 10),
            start_time=time(11, 0),
            end_time=time(12, 0),
        )
        adjacent.title = "Jadwal yang diedit"
        adjacent.save()
        self.assertEqual(Schedule.objects.filter(user=self.user).count(), 2)

    def test_focus_timer_is_idempotent_and_records_completion_once(self):
        token = uuid4()
        session, created = start_focus_session(
            self.user,
            token,
            FocusSession.SessionType.FOCUS,
            1,
        )
        duplicate, duplicate_created = start_focus_session(
            self.user,
            token,
            FocusSession.SessionType.FOCUS,
            1,
        )
        self.assertTrue(created)
        self.assertFalse(duplicate_created)
        self.assertEqual(duplicate.pk, session.pk)

        paused, changed = pause_focus_session(self.user, session.pk)
        self.assertTrue(changed)
        resumed, changed = resume_focus_session(self.user, paused.pk)
        self.assertTrue(changed)
        resumed.last_started_at = timezone.now() - timedelta(minutes=2)
        resumed.save(update_fields=["last_started_at"])
        completed, changed = complete_focus_session(self.user, resumed.pk)
        self.assertTrue(changed)
        self.assertEqual(completed.status, FocusSession.Status.COMPLETED)

        completed_again, changed = complete_focus_session(self.user, resumed.pk)
        self.assertFalse(changed)
        self.assertEqual(completed_again.pk, session.pk)

    def test_focus_session_api_does_not_expose_another_users_session(self):
        foreign_session = FocusSession.objects.create(
            user=self.other_user,
            session_type=FocusSession.SessionType.FOCUS,
            duration_minutes=25,
            remaining_seconds=1500,
            last_started_at=timezone.now(),
        )
        response = self.client.post(
            reverse(
                "tasks:focus_session_action",
                args=[foreign_session.pk, "pause"],
            )
        )
        self.assertEqual(response.status_code, 404)

    def test_calendar_feed_is_user_scoped(self):
        today = date.today()
        own_schedule = Schedule.objects.create(
            user=self.user,
            title="Jadwal saya",
            event_date=today,
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        Schedule.objects.create(
            user=self.other_user,
            title="Jadwal rahasia",
            event_date=today,
            start_time=time(12, 0),
            end_time=time(13, 0),
        )
        response = self.client.get(
            reverse("tasks:schedule_events"),
            {"start": today.isoformat(), "end": (today + timedelta(days=1)).isoformat()},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([event["id"] for event in response.json()], [f"schedule-{own_schedule.pk}"])

    def test_schedule_and_focus_pages_render(self):
        schedule_response = self.client.get(reverse("tasks:schedule_list"))
        focus_response = self.client.get(reverse("tasks:focus_timer"))

        self.assertEqual(schedule_response.status_code, 200)
        self.assertContains(schedule_response, 'id="schedule-calendar"')
        self.assertEqual(focus_response.status_code, 200)
        self.assertContains(focus_response, "Timer fokus")
