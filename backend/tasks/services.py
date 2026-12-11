from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import FocusSession


@transaction.atomic
def start_focus_session(user, client_token, session_type, duration_minutes, task=None):
    _lock_user(user)
    existing = FocusSession.objects.select_for_update().filter(
        user=user,
        client_token=client_token,
    ).first()
    if existing:
        return existing, False

    active_session = FocusSession.objects.select_for_update().filter(
        user=user,
        status__in=[FocusSession.Status.ACTIVE, FocusSession.Status.PAUSED],
    ).first()
    if active_session:
        raise ValidationError("Selesaikan atau batalkan sesi fokus yang sedang aktif terlebih dahulu.")

    now = timezone.now()
    session = FocusSession(
        user=user,
        task=task,
        client_token=client_token,
        session_type=session_type,
        duration_minutes=duration_minutes,
        remaining_seconds=duration_minutes * 60,
        started_at=now,
        last_started_at=now,
    )
    session.save()
    return session, True


def remaining_seconds(session, now=None):
    remaining = session.remaining_seconds
    if session.status == FocusSession.Status.ACTIVE and session.last_started_at:
        now = now or timezone.now()
        elapsed = max(int((now - session.last_started_at).total_seconds()), 0)
        remaining = max(remaining - elapsed, 0)
    return remaining


def get_active_session(user, client_token):
    return FocusSession.objects.filter(
        user=user,
        client_token=client_token,
        status__in=[FocusSession.Status.ACTIVE, FocusSession.Status.PAUSED],
    ).first()


def _lock_user(user):
    get_user_model().objects.select_for_update().get(pk=user.pk)


def _get_locked_session(user, session_id):
    return get_object_or_404(
        FocusSession.objects.select_for_update().filter(user=user),
        pk=session_id,
    )


@transaction.atomic
def pause_focus_session(user, session_id):
    _lock_user(user)
    session = _get_locked_session(user, session_id)
    if session.status != FocusSession.Status.ACTIVE:
        return session, False

    now = timezone.now()
    session.remaining_seconds = remaining_seconds(session, now)
    session.status = FocusSession.Status.PAUSED
    session.last_started_at = None
    session.paused_at = now
    session.save(
        update_fields=[
            "remaining_seconds",
            "status",
            "last_started_at",
            "paused_at",
        ]
    )
    return session, True


@transaction.atomic
def resume_focus_session(user, session_id):
    _lock_user(user)
    session = _get_locked_session(user, session_id)
    if session.status != FocusSession.Status.PAUSED:
        return session, False

    now = timezone.now()
    session.status = FocusSession.Status.ACTIVE
    session.last_started_at = now
    session.paused_at = None
    session.save(update_fields=["status", "last_started_at", "paused_at"])
    return session, True


@transaction.atomic
def cancel_focus_session(user, session_id):
    _lock_user(user)
    session = _get_locked_session(user, session_id)
    if session.status in [FocusSession.Status.COMPLETED, FocusSession.Status.CANCELLED]:
        return session, False

    session.status = FocusSession.Status.CANCELLED
    session.last_started_at = None
    session.paused_at = None
    session.save(update_fields=["status", "last_started_at", "paused_at"])
    return session, True


@transaction.atomic
def complete_focus_session(user, session_id):
    _lock_user(user)
    session = _get_locked_session(user, session_id)
    if session.status == FocusSession.Status.COMPLETED:
        return session, False
    if session.status != FocusSession.Status.ACTIVE:
        raise ValidationError("Timer harus berjalan sampai selesai sebelum sesi dicatat.")

    now = timezone.now()
    session.remaining_seconds = remaining_seconds(session, now)
    if session.remaining_seconds:
        raise ValidationError("Timer belum selesai.")

    session.status = FocusSession.Status.COMPLETED
    session.completed_at = now
    session.last_started_at = None
    session.save(
        update_fields=[
            "remaining_seconds",
            "status",
            "completed_at",
            "last_started_at",
        ]
    )
    return session, True
