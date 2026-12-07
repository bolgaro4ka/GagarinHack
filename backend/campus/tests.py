from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier
from unittest.mock import patch
from zoneinfo import ZoneInfo
from django.core.management import call_command
from django.db import connections
from django.test import TransactionTestCase
from rest_framework.test import APIClient
from .models import User, Room, Booking

ROOT = "/api/v1/"


class BookingTests(TransactionTestCase):
    def setUp(self):
        call_command("seed_demo")
        self.client = APIClient()
        self.user = User.objects.get(username="student")
        self.client.force_authenticate(self.user)
        self.room = Room.objects.get(name="Коворкинг А")
        self.payload = dict(
            room=self.room.pk, date="2026-12-08", start_time="13:00", end_time="14:00"
        )
        clock = patch(
            "campus.services.timezone.localtime",
            return_value=datetime(2026, 12, 7, 10, tzinfo=ZoneInfo("Europe/Moscow")),
        )
        clock.start()
        self.addCleanup(clock.stop)

    def book(self, **changes):
        return self.client.post(
            ROOT + "bookings/", self.payload | changes, format="json"
        )

    def test_guest_catalogue_and_seed(self):
        self.client.force_authenticate(None)
        call_command("seed_demo")
        rows = self.client.get(ROOT + "rooms/").json()
        self.assertEqual(
            {r["name"]: (r["capacity"], set(r["equipment_names"])) for r in rows},
            {
                "Коворкинг А": (8, {"Wi-Fi", "Экран"}),
                "Коворкинг Б": (12, {"Wi-Fi", "Проектор"}),
                "Переговорная": (4, {"Экран"}),
                "Читальный зал": (20, {"Wi-Fi"}),
                "Проектная аудитория": (10, {"Доска"}),
            },
        )
        self.assertEqual(Booking.objects.count(), 2)
        self.assertEqual(self.client.get(ROOT + "bookings/").status_code, 401)

    def test_adjacent(self):
        self.assertEqual(self.book().status_code, 201)

    def test_overlap(self):
        for start, end in [("12:30", "13:30"), ("12:05", "12:45"), ("11:30", "13:30")]:
            self.assertEqual(self.book(start_time=start, end_time=end).status_code, 409)

    def test_invalid_times(self):
        for start, end in [
            ("15:00", "14:00"),
            ("13:00", "13:00"),
            ("08:50", "10:00"),
            ("17:30", "18:10"),
        ]:
            self.assertEqual(self.book(start_time=start, end_time=end).status_code, 400)

    def test_cancel_releases(self):
        item = self.book().json()
        self.assertEqual(
            self.client.post(ROOT + f"bookings/{item['id']}/cancel/").status_code, 200
        )
        self.assertEqual(self.book().status_code, 201)
        self.assertEqual(Booking.objects.filter(status="cancelled").count(), 1)

    def test_limit_rooms_and_dates(self):
        self.assertEqual(self.book().status_code, 201)
        self.assertEqual(
            self.book(
                room=Room.objects.exclude(pk=self.room.pk).first().pk
            ).status_code,
            201,
        )
        self.assertEqual(self.book(date="2026-12-09").status_code, 201)
        self.assertEqual(self.book(date="2026-12-10").status_code, 409)

    def test_permissions(self):
        item = self.book().json()
        self.client.force_authenticate(User.objects.get(username="newcomer"))
        self.assertEqual(self.book().status_code, 403)
        self.assertEqual(
            self.client.post(ROOT + f"bookings/{item['id']}/cancel/").status_code, 404
        )
        self.client.force_authenticate(User.objects.get(username="manager"))
        self.assertEqual(
            self.client.patch(
                ROOT + f"rooms/{self.room.pk}/", {"capacity": 9}
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get(ROOT + "admin/users/").status_code, 403)

    def test_map_and_last_admin(self):
        admin = User.objects.get(username="admin")
        self.client.force_authenticate(admin)
        floor = self.room.floor
        path = ROOT + f"floors/{floor.pk}/map/"
        rows = self.client.get(path).json()
        rows[0]["x"] += 10
        self.assertEqual(self.client.put(path, rows, format="json").status_code, 200)
        self.assertEqual(self.client.get(path).json()[0]["x"], rows[0]["x"])
        self.assertEqual(
            self.client.patch(
                ROOT + f"admin/users/{admin.pk}/", {"is_active": False}, format="json"
            ).status_code,
            400,
        )

    def race(self, payloads, users=None):
        barrier = Barrier(2)

        def run(args):
            payload, user_id = args
            try:
                client = APIClient()
                client.force_authenticate(User.objects.get(pk=user_id))
                barrier.wait(timeout=10)
                return client.post(
                    ROOT + "bookings/", payload, format="json"
                ).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(
                sorted(pool.map(run, zip(payloads, users or [self.user.pk] * 2))),
                [201, 409],
            )

    def test_concurrent_room(self):
        self.race(
            [self.payload, self.payload],
            [self.user.pk, User.objects.get(username="admin").pk],
        )

    def test_concurrent_limit(self):
        self.book(date="2026-12-09")
        self.book(date="2026-12-10")
        self.race(
            [
                self.payload,
                self.payload
                | {"room": Room.objects.exclude(pk=self.room.pk).first().pk},
            ]
        )

    def test_registration_login_rotation_logout(self):
        client = APIClient(enforce_csrf_checks=True)
        body = {
            "username": "reader",
            "password": "NovelPass-845271",
            "email": "reader@example.invalid",
        }
        self.assertEqual(client.post(ROOT + "auth/register/", body).status_code, 201)
        self.assertEqual(User.objects.get(username="reader").approval_status, "pending")
        self.assertEqual(client.post(ROOT + "auth/login/", body).status_code, 403)
        csrf = client.get(ROOT + "auth/csrf/").json()["csrf"]

        def post(path, data=None):
            return client.post(
                ROOT + "auth/" + path + "/",
                data or {},
                format="json",
                HTTP_X_CSRFTOKEN=csrf,
            )

        login = post("login", body)
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.cookies["campus_refresh"]["httponly"])
        original = login.cookies["campus_refresh"].value
        refresh = post("refresh")
        self.assertEqual(refresh.status_code, 200)
        self.assertNotEqual(refresh.cookies["campus_refresh"].value, original)
        self.assertEqual(post("logout").status_code, 204)
        client.cookies["campus_refresh"] = original
        self.assertEqual(post("refresh").status_code, 401)

    def test_manager_reschedule_and_conflict(self):
        item = self.book().json()
        self.client.force_authenticate(User.objects.get(username="manager"))
        url = ROOT + f"bookings/{item['id']}/?all=1"
        self.assertEqual(
            self.client.patch(url, {"event_name": "Семинар"}).status_code, 200
        )
        self.assertEqual(
            self.client.patch(url, {"start_time": "12:30"}).status_code, 409
        )

    def test_optional_providers(self):
        from campus.oauth import enabled

        self.assertEqual(
            self.client.get(ROOT + "auth/providers/").json(), list(enabled)
        )
        self.assertEqual(
            self.client.get(ROOT + "auth/oauth/unknown/start/").status_code, 404
        )
