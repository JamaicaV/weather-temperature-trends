from django.contrib import admin
from .models import WeatherRecord

@admin.register(WeatherRecord)
class WeatherRecordAdmin(admin.ModelAdmin):
    list_display = ("location", "date", "temperature", "rainfall")
    list_filter = ("location", "date")
    search_fields = ("location",)
    date_hierarchy = "date"
