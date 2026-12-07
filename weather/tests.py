from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import WeatherRecord


User = get_user_model()


class AccountAndRoleTests(TestCase):
    def test_registration_creates_a_regular_user_and_logs_them_in(self):
        response = self.client.post(reverse("register"), {
            "username": "weather_reader",
            "password1": "Tide&Rain2026!",
            "password2": "Tide&Rain2026!",
            "is_staff": "on",
        })

        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        user = User.objects.get(username="weather_reader")
        self.assertFalse(user.is_staff)
        self.assertTrue("_auth_user_id" in self.client.session)

    def test_regular_user_can_view_analysis_but_cannot_manage_records(self):
        user = User.objects.create_user(username="reader", password="Tide&Rain2026!")
        self.client.force_login(user)

        self.assertEqual(self.client.get(reverse("user_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("weather_reports")).status_code, 200)
        self.assertEqual(self.client.get(reverse("records")).status_code, 200)
        self.assertEqual(self.client.get(reverse("live_weather")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("add_record")).status_code, 403)
        self.assertEqual(self.client.get(reverse("import_csv")).status_code, 403)
        self.assertEqual(self.client.get(reverse("historical_import")).status_code, 403)

    def test_admin_lands_on_admin_dashboard_and_can_manage_data(self):
        admin = User.objects.create_superuser(
            username="weather_admin",
            email="admin@example.com",
            password="Tide&Rain2026!",
        )
        self.client.force_login(admin)

        self.assertRedirects(
            self.client.get(reverse("dashboard")),
            reverse("admin_dashboard"),
        )
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("add_record")).status_code, 200)
        self.assertEqual(self.client.get(reverse("import_csv")).status_code, 200)
        self.assertEqual(self.client.get(reverse("historical_import")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:auth_user_changelist")).status_code, 200)

    def test_anonymous_users_are_sent_to_login(self):
        response = self.client.get(reverse("records"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('records')}",
            fetch_redirect_response=False,
        )

    def test_login_and_logout(self):
        User.objects.create_user(username="reader", password="Tide&Rain2026!")

        response = self.client.post(reverse("login"), {
            "username": "reader",
            "password": "Tide&Rain2026!",
        })
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        self.assertIn("_auth_user_id", self.client.session)

        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"), fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)


class RecordRoleTests(TestCase):
    def test_user_cannot_edit_or_delete_a_record(self):
        record = WeatherRecord.objects.create(
            location="Siay",
            date=date(2025, 1, 1),
            temperature=27.0,
            rainfall=5.0,
        )
        user = User.objects.create_user(username="reader", password="Tide&Rain2026!")
        self.client.force_login(user)

        self.assertEqual(self.client.get(reverse("edit_record", args=[record.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("delete_record", args=[record.pk])).status_code, 403)
