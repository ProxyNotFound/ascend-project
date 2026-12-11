from dataclasses import dataclass
from decimal import Decimal

from django.conf import settings

from .models import Course


@dataclass(frozen=True)
class PlannedCourse:
    credits: int
    grade: str


def calculate_gpa(courses):
    grade_points = settings.GRADE_POINTS
    weighted_points = Decimal("0")
    total_credits = 0

    for course in courses:
        point = grade_points.get(course.grade)
        if point is None:
            continue
        credits = course.credits
        weighted_points += Decimal(str(point)) * credits
        total_credits += credits

    if not total_credits:
        return None
    return (weighted_points / total_credits).quantize(Decimal("0.01"))


def calculate_semester_gpa(semester):
    courses = semester.courses.all()
    return calculate_gpa(courses)


def calculate_cumulative_gpa(user):
    courses = Course.objects.filter(semester__user=user).exclude(grade="")
    return calculate_gpa(courses)


def predict_gpa(user, planned_courses):
    completed_courses = Course.objects.filter(semester__user=user).exclude(grade="")
    courses = list(completed_courses)

    for planned_course in planned_courses:
        courses.append(planned_course)

    return calculate_gpa(courses)


def simulate_gpa(user, course_grades, target_gpa=None):
    """Return a GPA projection without changing saved Course grades."""
    courses = list(
        Course.objects.filter(semester__user=user).select_related("semester")
    )
    overridden_ids = set(course_grades)
    existing_courses = [
        course for course in courses if course.pk not in overridden_ids and course.grade
    ]
    valid_existing_courses = [
        course for course in existing_courses if course.grade in settings.GRADE_POINTS
    ]
    planned_courses = [
        PlannedCourse(credits=course.credits, grade=course_grades[course.pk])
        for course in courses
        if course.pk in overridden_ids
    ]
    simulated_gpa = calculate_gpa(existing_courses + planned_courses)

    required_average = None
    if target_gpa is not None and planned_courses:
        grade_points = settings.GRADE_POINTS
        base_credits = sum(course.credits for course in valid_existing_courses)
        base_points = sum(
            Decimal(str(grade_points[course.grade])) * course.credits
            for course in valid_existing_courses
        )
        valid_planned_courses = [
            course for course in planned_courses if course.grade in grade_points
        ]
        planned_credits = sum(course.credits for course in valid_planned_courses)
        if not planned_credits:
            return {
                "actual_gpa": calculate_gpa(courses),
                "simulated_gpa": simulated_gpa,
                "required_average": None,
            }
        required_average = (
            Decimal(target_gpa) * (base_credits + planned_credits) - base_points
        ) / planned_credits
        required_average = required_average.quantize(Decimal("0.01"))

    return {
        "actual_gpa": calculate_gpa(courses),
        "simulated_gpa": simulated_gpa,
        "required_average": required_average,
    }
