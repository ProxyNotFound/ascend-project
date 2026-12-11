from django import forms

from .models import Habit


class HabitForm(forms.ModelForm):
    class Meta:
        model = Habit
        fields = ["name", "description", "frequency", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}
