from django.urls import path

from . import views

app_name = "academics"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("semesters/", views.SemesterListView.as_view(), name="semester_list"),
    path("semesters/new/", views.SemesterCreateView.as_view(), name="semester_create"),
    path("semesters/<int:pk>/edit/", views.SemesterUpdateView.as_view(), name="semester_update"),
    path("semesters/<int:pk>/delete/", views.SemesterDeleteView.as_view(), name="semester_delete"),
    path("courses/", views.CourseListView.as_view(), name="course_list"),
    path("courses/new/", views.CourseCreateView.as_view(), name="course_create"),
    path("courses/<int:pk>/edit/", views.CourseUpdateView.as_view(), name="course_update"),
    path("courses/<int:pk>/delete/", views.CourseDeleteView.as_view(), name="course_delete"),
]
