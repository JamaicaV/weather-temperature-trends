import csv
import io
import ssl
import certifi
import json
from functools import wraps
from urllib.request import urlopen
from urllib.request import urlopen
from collections import defaultdict
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import redirect_to_login
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Sum, Max, Min, Count
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.dateparse import parse_date
from .forms import WeatherRecordForm
from .models import WeatherRecord


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_staff:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapped


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your account has been created.")
        return redirect("dashboard")

    return render(request, "registration/register.html", {"form": form})


def filtered_records(request):
    qs = WeatherRecord.objects.all()
    location = request.GET.get("location", "").strip()
    year = request.GET.get("year", "").strip()
    if location:
        qs = qs.filter(location__icontains=location)
    if year.isdigit():
        qs = qs.filter(date__year=int(year))
    return qs

def _dashboard_context(request):
    qs = filtered_records(request)
    stats = qs.aggregate(
        avg_temp=Avg("temperature"),
        total_rain=Sum("rainfall"),
        hottest=Max("temperature"),
        coldest=Min("temperature"),
        record_count=Count("id"),
    )
    hottest_record = qs.order_by("-temperature").first()
    coldest_record = qs.order_by("temperature").first()

    monthly = defaultdict(lambda: {"temps": [], "rain": 0.0, "days": 0})
    for item in qs:
        key = item.date.month
        monthly[key]["temps"].append(item.temperature)
        monthly[key]["rain"] += item.rainfall
        monthly[key]["days"] += 1

    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    temp_labels, temp_values, rain_values = [], [], []
    for month in range(1, 13):
        temp_labels.append(month_names[month - 1])
        values = monthly[month]["temps"]
        temp_values.append(round(sum(values) / len(values), 1) if values else None)
        rain_values.append(round(monthly[month]["rain"], 1))

    valid_months = [(i, v) for i, v in enumerate(temp_values) if v is not None]
    hottest_month = max(valid_months, key=lambda x: x[1]) if valid_months else None
    coldest_month = min(valid_months, key=lambda x: x[1]) if valid_months else None
    rain_month = max(enumerate(rain_values), key=lambda x: x[1]) if qs.exists() else None

    years = sorted(set(qs.values_list("date__year", flat=True)))
    year_labels, year_temps, year_rain = [], [], []
    for year in years:
        year_qs = qs.filter(date__year=year)
        year_labels.append(str(year))
        year_temps.append(round(year_qs.aggregate(v=Avg("temperature"))["v"], 1))
        year_rain.append(round(year_qs.aggregate(v=Sum("rainfall"))["v"] or 0, 1))

    context = {
        "stats": stats, "hottest_record": hottest_record, "coldest_record": coldest_record,
        "hottest_month": (month_names[hottest_month[0]], hottest_month[1]) if hottest_month else None,
        "coldest_month": (month_names[coldest_month[0]], coldest_month[1]) if coldest_month else None,
        "rain_month": (month_names[rain_month[0]], rain_month[1]) if rain_month else None,
        "month_labels": temp_labels,
        "temp_values": temp_values, "rain_values": rain_values,
        "year_labels": year_labels, "year_temps": year_temps, "year_rain": year_rain,
        "locations": WeatherRecord.objects.values_list("location", flat=True).distinct().order_by("location"),
        "selected_location": request.GET.get("location", ""),
        "selected_year": request.GET.get("year", ""),
        "recent_records": qs[:8],
    }
    return context


@login_required
def dashboard(request):
    return redirect("admin_dashboard" if request.user.is_staff else "user_dashboard")


@login_required
def user_dashboard(request):
    if request.user.is_staff:
        return redirect("admin_dashboard")
    return render(request, "weather/dashboard.html", _dashboard_context(request))


@login_required
def weather_reports(request):
    return render(request, "weather/dashboard.html", _dashboard_context(request))


@admin_required
def admin_dashboard(request):
    stats = WeatherRecord.objects.aggregate(
        record_count=Count("id"),
        avg_temp=Avg("temperature"),
        total_rain=Sum("rainfall"),
    )
    return render(request, "weather/admin_dashboard.html", {
        "stats": stats,
        "user_count": get_user_model().objects.count(),
        "recent_records": WeatherRecord.objects.all()[:8],
    })



@login_required
def records(request):
    qs = filtered_records(request)
    return render(request, "weather/records.html", {
        "records": qs, "location": request.GET.get("location", ""),
        "year": request.GET.get("year", ""),
    })

@admin_required
def add_record(request):
    form = WeatherRecordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Weather record added.")
        return redirect("records")
    return render(request, "weather/record_form.html", {"form": form, "heading": "Add weather record"})

@admin_required
def edit_record(request, pk):
    record = get_object_or_404(WeatherRecord, pk=pk)
    form = WeatherRecordForm(request.POST or None, instance=record)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Weather record updated.")
        return redirect("records")
    return render(request, "weather/record_form.html", {"form": form, "heading": "Edit weather record"})

@admin_required
def delete_record(request, pk):
    record = get_object_or_404(WeatherRecord, pk=pk)
    if request.method == "POST":
        record.delete()
        messages.success(request, "Weather record deleted.")
        return redirect("records")
    return render(request, "weather/confirm_delete.html", {"record": record})

@admin_required
def import_csv(request):
    if request.method == "POST" and request.FILES.get("csv_file"):
        try:
            decoded = request.FILES["csv_file"].read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(decoded))
            required = {"location", "date", "temperature", "rainfall"}
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                raise ValueError("CSV headers must be: location,date,temperature,rainfall")
            created = 0
            for row in reader:
                record_date = parse_date(row["date"].strip())
                if not record_date:
                    continue
                WeatherRecord.objects.update_or_create(
                    location=row["location"].strip(),
                    date=record_date,
                    defaults={"temperature": float(row["temperature"]), "rainfall": float(row["rainfall"] or 0)}
                )
                created += 1
            messages.success(request, f"Imported or updated {created} records.")
            return redirect("records")
        except (ValueError, KeyError, UnicodeDecodeError) as exc:
            messages.error(request, f"Could not import CSV: {exc}")
    return render(request, "weather/import_csv.html")

@login_required
def export_csv(request):
    qs = filtered_records(request).order_by("date", "location")
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="weather_records.csv"'
    writer = csv.writer(response)
    writer.writerow(["location", "date", "temperature", "rainfall"])
    for row in qs:
        writer.writerow([row.location, row.date.isoformat(), row.temperature, row.rainfall])
    return response
# =====================================
# REAL-TIME AND HISTORICAL WEATHER API
# =====================================

import json
from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from datetime import timedelta

from django.utils import timezone
from django.utils.dateparse import parse_date
from django.shortcuts import render


def get_weather_api(url1, params):
    query = urlencode(params)
    full_url = url1 + "?" + query

    context = ssl.create_default_context(
        cafile=certifi.where()
    )

    with urlopen(
        full_url,
        timeout=30,
        context=context
    ) as response:
        return json.loads(response.read().decode("utf-8"))



def get_location_coordinates(place):
    data = get_weather_api(
        "https://geocoding-api.open-meteo.com/v1/search",
        {
            "name": place,
            "count": 10,
            "language": "en",
            "format": "json",
            "countryCode": "PH"
        }
    )

    results = data.get("results", [])

    # Only accept locations in the Philippines
    results = [
        item for item in results
        if item.get("country_code") == "PH"
    ]

    if not results:
        raise ValueError(
            f"Location '{place}' not found in the Philippines. "
            "Please check the location name."
        )

    # Prefer Siay in Zamboanga Sibugay
    location = next(
        (
            item for item in results
            if item.get("name", "").lower() == "siay"
            and "Zamboanga Sibugay" in (
                item.get("admin2") or ""
            )
        ),
        results[0]
    )

    name = ", ".join(
        str(x) for x in [
            location.get("name"),
            location.get("admin2"),
            location.get("admin1"),
            location.get("country")
        ] if x
    )

    return (
        location["latitude"],
        location["longitude"],
        name
    )


# =====================================
# REAL-TIME WEATHER
# =====================================

@login_required
def live_weather(request):
    place = request.GET.get("location", "Siay").strip()

    current = None
    forecast = []
    location_name = None
    error = None

    if place:
        try:
            coordinates = get_location_coordinates(place)

            if coordinates is None:
                raise ValueError("Location not found.")

            latitude, longitude, location_name = coordinates

            data = get_weather_api(
                "https://api.open-meteo.com/v1/forecast",
                {
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": (
                        "temperature_2m,"
                        "relative_humidity_2m,"
                        "apparent_temperature,"
                        "precipitation,"
                        "weather_code"
                    ),
                    "daily": (
                        "temperature_2m_max,"
                        "temperature_2m_min,"
                        "precipitation_sum,"
                        "weather_code"
                    ),
                    "timezone": "auto"
                }
            )

            current = data.get("current")
            daily = data.get("daily", {})

            for i, day in enumerate(daily.get("time", [])):
                forecast.append({
                    "date": day,
                    "max": daily["temperature_2m_max"][i],
                    "min": daily["temperature_2m_min"][i],
                    "rain": daily["precipitation_sum"][i],
                    "code": daily["weather_code"][i],
                })

        except (
            ValueError,
            HTTPError,
            URLError,
            TimeoutError,
            KeyError,
            json.JSONDecodeError
        ):
            error = (
                "Unable to retrieve weather information. "
                "Check your internet connection or location."
            )

    return render(
        request,
        "weather/live_weather.html",
        {
            "place": place,
            "location_name": location_name,
            "current": current,
            "forecast": forecast,
            "error": error
        }
    )
    


# =====================================
# IMPORT HISTORICAL WEATHER DATA
# =====================================

@admin_required
def historical_import(request):

    result = None
    error = None

    if request.method == "POST":

        place = request.POST.get("location", "").strip()
        start = request.POST.get("start_date", "")
        end = request.POST.get("end_date", "")

        try:

            if not place:
                raise ValueError("Please enter a location.")

            start_date = parse_date(start)
            end_date = parse_date(end)

            yesterday = timezone.localdate() - timedelta(days=1)

            if not start_date or not end_date:
                raise ValueError("Please enter valid dates.")

            if start_date > end_date:
                raise ValueError("Start date must be before end date.")

            if end_date > yesterday:
                raise ValueError(
                    "Historical data must end yesterday or earlier."
                )

            if (end_date - start_date).days > 3660:
                raise ValueError(
                    "Please import no more than 10 years at a time."
                )

            coordinates = get_location_coordinates(place)

            if coordinates is None:
                raise ValueError(
                    f"Location '{place}' not found. Please check the location name."
                )

            latitude, longitude, location_name = coordinates

            data = get_weather_api(
                "https://archive-api.open-meteo.com/v1/archive",
                {
                    "latitude": latitude,
                    "longitude": longitude,
                    "start_date": start,
                    "end_date": end,

                    "daily": (
                        "temperature_2m_mean,"
                        "precipitation_sum"
                    ),

                    "timezone": "Asia/Manila"
                }
            )

            daily = data.get("daily", {})

            dates = daily.get("time", [])
            temperatures = daily.get(
                "temperature_2m_mean", []
            )
            rainfall = daily.get(
                "precipitation_sum", []
            )

            saved = 0

            for i, day in enumerate(dates):

                if i >= len(temperatures):
                    continue

                if temperatures[i] is None:
                    continue

                rain = (
                    rainfall[i]
                    if i < len(rainfall)
                    and rainfall[i] is not None
                    else 0
                )

                WeatherRecord.objects.update_or_create(
                    location=location_name,
                    date=parse_date(day),

                    defaults={
                        "temperature": float(temperatures[i]),
                        "rainfall": float(rain)
                    }
                )

                saved += 1

            result = {
                "location": location_name,
                "saved": saved,
                "start": start,
                "end": end
            }

        except (ValueError, HTTPError, URLError,
                TimeoutError, KeyError, json.JSONDecodeError) as exc:

            if isinstance(exc, ValueError):
                   error = str(exc)
            else:
                   error = f"Weather API error: {exc}"

    return render(
        request,
        "weather/historical_import.html",
        {
            "result": result,
            "error": error
        }
    )