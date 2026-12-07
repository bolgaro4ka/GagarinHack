from datetime import time
from django.contrib.auth.models import AbstractUser
from django.db import models


def choices(*items):
    return [(v, v) for v in items]


class User(AbstractUser):
    middle_name = models.CharField(max_length=100, blank=True)
    organization = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    role = models.CharField(
        max_length=12, choices=choices("user", "manager", "admin"), default="user"
    )
    approval_status = models.CharField(
        max_length=12,
        choices=choices("pending", "approved", "rejected"),
        default="pending",
    )
    updated_at = models.DateTimeField(auto_now=True)


class Building(models.Model):
    name = models.CharField(max_length=120, unique=True)
    address = models.CharField(max_length=250)
    description = models.TextField(blank=True)
    image = models.URLField(blank=True)
    opening_time = models.TimeField(default=time(9))
    closing_time = models.TimeField(default=time(18))
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Floor(models.Model):
    building = models.ForeignKey(
        Building, on_delete=models.PROTECT, related_name="floors"
    )
    number = models.IntegerField()
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    has_map = models.BooleanField(default=False)
    map_width = models.PositiveIntegerField(default=800)
    map_height = models.PositiveIntegerField(default=360)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("building", "number")


class Equipment(models.Model):
    name = models.CharField(max_length=100, unique=True)


class Room(models.Model):
    floor = models.ForeignKey(Floor, on_delete=models.PROTECT, related_name="rooms")
    number = models.CharField(max_length=24)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    capacity = models.PositiveIntegerField(db_index=True)
    equipment = models.ManyToManyField(Equipment, blank=True)
    has_air_conditioning = models.BooleanField(default=False)
    is_accessible = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    image = models.URLField(blank=True)
    opening_time = models.TimeField(null=True, blank=True)
    closing_time = models.TimeField(null=True, blank=True)

    class Meta:
        unique_together = ("floor", "number")

    @property
    def hours(self):
        b = self.floor.building
        return max(b.opening_time, self.opening_time or b.opening_time), min(
            b.closing_time, self.closing_time or b.closing_time
        )


class FloorMapElement(models.Model):
    floor = models.ForeignKey(Floor, on_delete=models.CASCADE, related_name="elements")
    room = models.ForeignKey(Room, on_delete=models.PROTECT, null=True, blank=True)
    type = models.CharField(
        max_length=20,
        choices=choices(
            "room", "corridor", "stairs", "elevator", "entrance", "wall", "decorative"
        ),
    )
    label = models.CharField(max_length=100, blank=True)
    x = models.IntegerField(default=0)
    y = models.IntegerField(default=0)
    width = models.PositiveIntegerField(default=100)
    height = models.PositiveIntegerField(default=60)
    rotation = models.IntegerField(default=0)
    color = models.CharField(max_length=7, default="#d4e4cc")
    z_index = models.IntegerField(default=0)

    class Meta:
        ordering = ["z_index", "id"]


class Booking(models.Model):
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="bookings")
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="bookings")
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="+")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    event_name = models.CharField(max_length=160, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=12, choices=choices("active", "cancelled"), default="active"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cancelled_at = models.DateTimeField(null=True)
    cancelled_by = models.ForeignKey(
        User, on_delete=models.PROTECT, null=True, related_name="+"
    )

    class Meta:
        indexes = [
            models.Index(fields=["room", "date", "status", "start_time"]),
            models.Index(fields=["user", "status", "date"]),
        ]
        ordering = ["date", "start_time", "id"]


class Seed(models.Model):
    key = models.CharField(max_length=100, primary_key=True)


class Identity(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    provider = models.CharField(max_length=20)
    subject = models.CharField(max_length=255)

    class Meta:
        unique_together = ("provider", "subject")
