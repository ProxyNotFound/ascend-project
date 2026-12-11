from django.urls import path

from . import views

app_name = "tasks"

urlpatterns = [
    path("", views.TaskListView.as_view(), name="task_list"),
    path("new/", views.TaskCreateView.as_view(), name="task_create"),
    path("<int:pk>/edit/", views.TaskUpdateView.as_view(), name="task_update"),
    path("<int:pk>/delete/", views.TaskDeleteView.as_view(), name="task_delete"),
    path("schedule/", views.ScheduleListView.as_view(), name="schedule_list"),
    path("schedule/events/", views.schedule_events, name="schedule_events"),
    path("schedule/new/", views.ScheduleCreateView.as_view(), name="schedule_create"),
    path("schedule/<int:pk>/edit/", views.ScheduleUpdateView.as_view(), name="schedule_update"),
    path("schedule/<int:pk>/delete/", views.ScheduleDeleteView.as_view(), name="schedule_delete"),
    path("focus/", views.focus_timer, name="focus_timer"),
    path("focus/session/", views.focus_session_start, name="focus_session_start"),
    path("focus/session/state/", views.focus_session_state, name="focus_session_state"),
    path(
        "focus/session/<int:session_id>/<str:action>/",
        views.focus_session_action,
        name="focus_session_action",
    ),
]
