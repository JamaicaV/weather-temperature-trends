from django import forms
from .models import WeatherRecord

class WeatherRecordForm(forms.ModelForm):
    class Meta:
        model = WeatherRecord
        fields = ["location", "date", "temperature", "rainfall"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "location": forms.TextInput(attrs={"placeholder": "e.g. Siay, Zamboanga del Sur"}),
            "temperature": forms.NumberInput(attrs={"step": "0.1"}),
            "rainfall": forms.NumberInput(attrs={"step": "0.1", "min": "0"}),
        }
