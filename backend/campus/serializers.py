from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from rest_framework import serializers as s
from .models import Building, Floor, Room, Equipment, FloorMapElement, Booking, User


class Profile(s.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "middle_name",
            "phone",
            "organization",
            "email",
            "role",
            "approval_status",
            "is_active",
            "date_joined",
        )
        read_only_fields = (
            "id",
            "username",
            "role",
            "approval_status",
            "is_active",
            "date_joined",
        )


class Member(Profile):
    password = s.CharField(
        write_only=True, required=False, validators=[validate_password]
    )

    class Meta(Profile.Meta):
        fields = (*Profile.Meta.fields, "password")
        read_only_fields = ("id", "username", "date_joined")

    def update(self, instance, data):
        if password := data.pop("password", None):
            instance.set_password(password)
        return super().update(instance, data)


class Registration(s.ModelSerializer):
    password = s.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ("username", "password", "email", "first_name", "last_name")
        extra_kwargs = {"email": {"required": True}}

    def create(self, data):
        return User.objects.create_user(**data)


class BuildingData(s.ModelSerializer):
    class Meta:
        model = Building
        fields = "__all__"

    def validate(self, data):
        for key in ("opening_time", "closing_time"):
            data.setdefault(
                key, getattr(self.instance, key, Building._meta.get_field(key).default)
            )
        if data["opening_time"] >= data["closing_time"]:
            raise s.ValidationError("Проверьте часы работы.")
        return data


class FloorData(s.ModelSerializer):
    class Meta:
        model = Floor
        fields = "__all__"


class EquipmentData(s.ModelSerializer):
    class Meta:
        model = Equipment
        fields = "__all__"


class RoomData(s.ModelSerializer):
    available = s.BooleanField(read_only=True, allow_null=True, default=None)
    building = s.IntegerField(source="floor.building_id", read_only=True)
    floor_number = s.IntegerField(source="floor.number", read_only=True)
    building_name = s.CharField(source="floor.building.name", read_only=True)
    equipment_names = s.SlugRelatedField(
        source="equipment", many=True, read_only=True, slug_field="name"
    )
    hours = s.ListField(child=s.TimeField(), read_only=True)

    class Meta:
        model = Room
        fields = "__all__"
        extra_kwargs = {"capacity": {"min_value": 1}}

    def validate(self, data):
        floor = data.get("floor", getattr(self.instance, "floor", None))
        if floor:
            start = (
                data.get("opening_time", getattr(self.instance, "opening_time", None))
                or floor.building.opening_time
            )
            end = (
                data.get("closing_time", getattr(self.instance, "closing_time", None))
                or floor.building.closing_time
            )
            if max(start, floor.building.opening_time) >= min(
                end, floor.building.closing_time
            ):
                raise s.ValidationError(
                    "Рабочий интервал аудитории должен попадать в часы работы здания."
                )
        return data


class Element(s.ModelSerializer):
    color = s.CharField(validators=[RegexValidator(r"^#[0-9a-fA-F]{6}$")])

    class Meta:
        model = FloorMapElement
        exclude = ("floor",)
        extra_kwargs = {"width": {"min_value": 1}, "height": {"min_value": 1}}


class BookingData(s.ModelSerializer):
    room_name = s.CharField(source="room.name", read_only=True)
    username = s.CharField(source="user.username", read_only=True)

    class Meta:
        model = Booking
        fields = "__all__"
        read_only_fields = ("created_by", "cancelled_by", "cancelled_at", "status")
        extra_kwargs = {"user": {"required": False}}


class Interval(s.Serializer):
    date = s.DateField()
    start_time = s.TimeField()
    end_time = s.TimeField()

    def validate(self, data):
        if data["start_time"] >= data["end_time"]:
            raise s.ValidationError("Окончание должно быть позже начала.")
        return data
