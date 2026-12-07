from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class WeatherRecord(models.Model):
    location = models.CharField(max_length=120)
    date = models.DateField()
    temperature = models.FloatField(help_text="Average daily temperature in °C")
    rainfall = models.FloatField(default=0, validators=[MinValueValidator(0)], help_text="Rainfall in millimeters (mm)")

    class Meta:
        ordering = ["-date", "location"]
        constraints = [
            models.UniqueConstraint(fields=["location", "date"], name="unique_weather_location_date")
        ]

    def __str__(self):
        return f"{self.location} - {self.date}: {self.temperature}°C"
