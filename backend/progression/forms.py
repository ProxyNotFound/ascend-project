from django import forms

from .models import Quest


class QuestForm(forms.ModelForm):
    class Meta:
        model = Quest
        fields = [
            "title",
            "description",
            "frequency",
            "period_start",
            "target_type",
            "target_count",
            "xp_reward",
        ]
        labels = {
            "title": "Nama quest",
            "description": "Deskripsi",
            "frequency": "Periode",
            "period_start": "Tanggal mulai periode",
            "target_type": "Jenis target",
            "target_count": "Jumlah target",
            "xp_reward": "Hadiah XP",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "period_start": forms.DateInput(attrs={"type": "date"}),
            "target_count": forms.NumberInput(attrs={"min": 1, "max": 100}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["target_count"].min_value = 1
        self.fields["target_count"].max_value = 100
