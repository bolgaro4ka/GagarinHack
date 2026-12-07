import os
from django.core.management.base import BaseCommand
from django.db import transaction
from campus.models import (
    User,
    Building,
    Floor,
    Equipment,
    Room,
    Booking,
    FloorMapElement,
)


class Command(BaseCommand):
    help = "Загрузить исходный набор помещений и локальные демонстрационные аккаунты"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        from campus.models import Seed

        marker, created = Seed.objects.get_or_create(key="demo-v1")
        if not created:
            return
        users = {}
        for login, role, status in [
            ("student", "user", "approved"),
            ("newcomer", "user", "pending"),
            ("manager", "manager", "approved"),
            ("admin", "admin", "approved"),
        ]:
            users[login] = User.objects.create_user(
                login,
                password=os.environ["DEMO_PASSWORD"],
                role=role,
                approval_status=status,
            )
        building = Building.objects.create(
            name="СмолГУ",
            address="Смоленск · учебный кампус",
            description="Демонстрационное здание Смоленского государственного университета. План и размещение аудиторий условные.",
        )
        first, second = [
            Floor.objects.create(
                building=building, number=i, name=f"Этаж {i}", has_map=i == 1
            )
            for i in (1, 2)
        ]
        fixtures = [
            ("Коворкинг А", 8, ["Wi-Fi", "Экран"]),
            ("Коворкинг Б", 12, ["Wi-Fi", "Проектор"]),
            ("Переговорная", 4, ["Экран"]),
            ("Читальный зал", 20, ["Wi-Fi"]),
            ("Проектная аудитория", 10, ["Доска"]),
        ]
        for i, (name, capacity, equipment) in enumerate(fixtures):
            floor = first if i < 3 else second
            room = Room.objects.create(
                floor=floor,
                name=name,
                number=str(floor.number * 100 + i + 1),
                capacity=capacity,
                is_accessible=i < 3,
                has_air_conditioning=i in (0, 1, 3),
            )
            room.equipment.set(
                [Equipment.objects.get_or_create(name=label)[0] for label in equipment]
            )
            if i < 3:
                FloorMapElement.objects.create(
                    floor=floor,
                    room=room,
                    type="room",
                    label=name,
                    x=22 + i * 254,
                    y=38,
                    width=246,
                    height=170,
                )
            if i in (0, 2):
                start = 12 + i
                Booking.objects.create(
                    room=room,
                    user=users["manager"],
                    created_by=users["manager"],
                    date="2026-12-08",
                    start_time=f"{start}:00",
                    end_time=f"{start + 1}:00",
                    event_name="Занятие",
                )
        FloorMapElement.objects.create(
            floor=first,
            type="corridor",
            label="Коридор",
            x=22,
            y=218,
            width=754,
            height=72,
            color="#d7dddb",
        )
