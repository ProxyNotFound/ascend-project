from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Semester(models.Model):
    class Term(models.TextChoices):
        ODD = "odd", "Ganjil"
        EVEN = "even", "Genap"
        SUMMER = "summer", "Pendek"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="semesters",
    )
    term = models.CharField(max_length=10, choices=Term.choices)
    academic_year = models.CharField(max_length=9, help_text="Contoh: 2025/2026")
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date", "term"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "academic_year", "term"],
                name="unique_user_semester_per_year",
            )
        ]

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "Tanggal akhir harus setelah tanggal mulai."})
        if self.is_current and self.user_id:
            current_semesters = Semester.objects.filter(user_id=self.user_id, is_current=True)
            if self.pk:
                current_semesters = current_semesters.exclude(pk=self.pk)
            if current_semesters.exists():
                raise ValidationError({"is_current": "Akun hanya dapat memiliki satu semester aktif."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_term_display()} {self.academic_year}"


class Course(models.Model):
    class Grade(models.TextChoices):
        A = "A", "A"
        AB = "AB", "AB"
        B = "B", "B"
        BC = "BC", "BC"
        C = "C", "C"
        D = "D", "D"
        E = "E", "E"

    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name="courses",
    )
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=120)
    credits = models.PositiveSmallIntegerField()
    grade = models.CharField(max_length=2, choices=Grade.choices, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["semester", "code"],
                name="unique_course_code_per_semester",
            ),
            models.CheckConstraint(
                condition=models.Q(credits__gt=0),
                name="course_credits_positive",
            ),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"
