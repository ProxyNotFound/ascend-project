from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.conf import settings
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import CourseForm, GPASimulationForm, SemesterForm
from .models import Course, Semester
from .services import (
    calculate_cumulative_gpa,
    calculate_semester_gpa,
    simulate_gpa,
)


class UserSemesterQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class SemesterListView(UserSemesterQuerysetMixin, ListView):
    model = Semester
    template_name = "academics/semester_list.html"
    context_object_name = "semesters"

    def get_queryset(self):
        return super().get_queryset().prefetch_related("courses")


class SemesterCreateView(LoginRequiredMixin, CreateView):
    model = Semester
    form_class = SemesterForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("academics:semester_list")
    extra_context = {"page_title": "Tambah semester", "submit_label": "Simpan semester"}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class SemesterUpdateView(UserSemesterQuerysetMixin, UpdateView):
    model = Semester
    form_class = SemesterForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("academics:semester_list")
    extra_context = {"page_title": "Ubah semester", "submit_label": "Simpan perubahan"}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class SemesterDeleteView(UserSemesterQuerysetMixin, DeleteView):
    model = Semester
    template_name = "shared/confirm_delete.html"
    success_url = reverse_lazy("academics:semester_list")
    extra_context = {"page_title": "Hapus semester"}


class CourseQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().filter(semester__user=self.request.user)


class CourseListView(CourseQuerysetMixin, ListView):
    model = Course
    template_name = "academics/course_list.html"
    context_object_name = "courses"

    def get_queryset(self):
        return super().get_queryset().select_related("semester")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["has_semesters"] = Semester.objects.filter(user=self.request.user).exists()
        return context


class CourseFormMixin:
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class CourseCreateView(LoginRequiredMixin, CourseFormMixin, CreateView):
    model = Course
    form_class = CourseForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("academics:course_list")
    extra_context = {"page_title": "Tambah mata kuliah", "submit_label": "Simpan mata kuliah"}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["show_semester_prerequisite"] = True
        context["has_semesters"] = Semester.objects.filter(user=self.request.user).exists()
        return context


class CourseUpdateView(CourseQuerysetMixin, CourseFormMixin, UpdateView):
    model = Course
    form_class = CourseForm
    template_name = "shared/form.html"
    success_url = reverse_lazy("academics:course_list")
    extra_context = {"page_title": "Ubah mata kuliah", "submit_label": "Simpan perubahan"}


class CourseDeleteView(CourseQuerysetMixin, DeleteView):
    model = Course
    template_name = "shared/confirm_delete.html"
    success_url = reverse_lazy("academics:course_list")
    extra_context = {"page_title": "Hapus mata kuliah"}


@login_required
def overview(request):
    simulation_form = GPASimulationForm(
        request.POST or None,
        user=request.user,
    )
    simulation_result = None
    if request.method == "POST" and simulation_form.is_valid():
        overrides = simulation_form.course_grades
        target_gpa = simulation_form.cleaned_data["target_gpa"]
        simulation_result = simulate_gpa(request.user, overrides, target_gpa)

    semesters = Semester.objects.filter(user=request.user).prefetch_related("courses")
    selected_course_ids = {
        int(pk) for pk in simulation_form["courses"].value() or [] if str(pk).isdigit()
    }
    semester_rows = [
        {"semester": semester, "gpa": calculate_semester_gpa(semester)}
        for semester in semesters
    ]
    return render(
        request,
        "academics/overview.html",
        {
            "cumulative_gpa": calculate_cumulative_gpa(request.user),
            "semester_rows": semester_rows,
            "has_semesters": bool(semester_rows),
            "simulation_form": simulation_form,
            "simulation_result": simulation_result,
            "simulation_courses": Course.objects.filter(
                semester__user=request.user
            ).select_related("semester"),
            "selected_course_ids": selected_course_ids,
            "grade_choices": [
                choice for choice in Course.Grade.choices if choice[0]
            ],
            "max_grade_point": max(
                (float(value) for value in settings.GRADE_POINTS.values()),
                default=4.0,
            ),
        },
    )
