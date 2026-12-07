from drf_spectacular.utils import inline_serializer
from rest_framework import serializers as s

CSRFData = inline_serializer(
    "CsrfToken", {"csrf": s.CharField(), "has_session": s.BooleanField()}
)
Credentials = inline_serializer(
    "Credentials", {"username": s.CharField(), "password": s.CharField(write_only=True)}
)
Access = inline_serializer("AccessToken", {"access": s.CharField()})
HealthData = inline_serializer("Health", {"status": s.CharField()})
Organizer = inline_serializer(
    "Organizer", {"id": s.IntegerField(), "username": s.CharField()}, many=True
)
Statistics = inline_serializer(
    "Statistics",
    {
        "rooms": s.IntegerField(),
        "buildings": s.IntegerField(),
        "by_room": s.ListField(child=s.DictField()),
    },
)

OccupiedSlot = inline_serializer(
    "OccupiedSlot",
    {"date": s.DateField(), "start_time": s.TimeField(), "end_time": s.TimeField()},
    many=True,
)
Availability = inline_serializer("Availability", {"available": s.BooleanField()})
