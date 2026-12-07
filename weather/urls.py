from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("dashboard/", views.user_dashboard, name="user_dashboard"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("reports/", views.weather_reports, name="weather_reports"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/login/", auth_views.LoginView.as_view(
        template_name="registration/login.html",
        redirect_authenticated_user=True,
    ), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("records/", views.records, name="records"),
    path("records/add/", views.add_record, name="add_record"),
    path("records/<int:pk>/edit/", views.edit_record, name="edit_record"),
    path("records/<int:pk>/delete/", views.delete_record, name="delete_record"),
    path("import/", views.import_csv, name="import_csv"),
    path("export/", views.export_csv, name="export_csv"),

    # NEW FEATURES
    path("live-weather/", views.live_weather, name="live_weather"),
    path("historical-import/", views.historical_import, name="historical_import"),
]
