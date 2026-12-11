from django import forms
from django.conf import settings

from .models import Course, Semester


class SemesterForm(forms.ModelForm):
    class Meta:
        model = Semester
        fields = ["term", "academic_year", "start_date", "end_date", "is_current"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and not self.instance.pk:
            self.instance.user = user


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["semester", "code", "name", "credits", "grade"]
        labels = {
            "semester": "Semester",
            "code": "Kode mata kuliah",
            "name": "Nama mata kuliah",
            "credits": "Jumlah SKS",
            "grade": "Nilai",
        }
        widgets = {
            "code": forms.TextInput(attrs={"placeholder": "Contoh: IF101"}),
            "name": forms.TextInput(attrs={"placeholder": "Contoh: Algoritma dan Pemrograman"}),
            "credits": forms.NumberInput(attrs={"min": 1, "max": 30}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["semester"].queryset = Semester.objects.filter(user=user)
        self.fields["credits"].min_value = 1


class GPAPredictionForm(forms.Form):
    credits = forms.IntegerField(min_value=1, max_value=30, initial=3)
    grade = forms.ChoiceField(choices=Course.Grade.choices)


class GPASimulationForm(forms.Form):
    courses = forms.ModelMultipleChoiceField(
        queryset=Course.objects.none(),
        required=True,
        widget=forms.SelectMultiple(attrs={"id": "gpa-courses"}),
        label="Pilih mata kuliah yang ingin disimulasikan",
    )
    target_gpa = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=4,
        decimal_places=2,
        label="Target IPK",
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["courses"].queryset = Course.objects.filter(
            semester__user=user
        ).select_related("semester")
        self.fields["target_gpa"].max_value = max(
            (float(point) for point in settings.GRADE_POINTS.values()),
            default=4.0,
        )
        self.course_grades = {}

    def clean(self):
        cleaned_data = super().clean()
        selected_courses = cleaned_data.get("courses", [])
        valid_grades = {grade for grade, _ in Course.Grade.choices if grade}
        for course in selected_courses:
            grade = self.data.get(f"grade_{course.pk}", "")
            if grade not in valid_grades:
                self.add_error(
                    "courses",
                    f"Pilih nilai yang valid untuk {course.code} — {course.name}.",
                )
                continue
            self.course_grades[course.pk] = grade
        return cleaned_data
