from datetime import datetime, time, timedelta
from django.db import transaction
from django.db.models import Q, Exists, OuterRef, Case, When, Value, BooleanField
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from .schema import OccupiedSlot, Availability
from rest_framework import viewsets, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Building, Floor, Room, Equipment, FloorMapElement
from .serializers import (
    BuildingData,
    FloorData,
    RoomData,
    EquipmentData,
    Element,
    Interval,
)
from .services import overlaps, staff


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return staff(request.user) and request.user.role == "admin"


class CatalogAccess(IsAdmin):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or super().has_permission(request, view)


class Catalog(viewsets.ModelViewSet):
    permission_classes = [CatalogAccess]
    http_method_names = ["get", "post", "patch", "head", "options", "put"]

    def get_queryset(self):
        qs = super().get_queryset().order_by("id")
        if self.request.query_params.get(
            "archived"
        ) == "1" and IsAdmin().has_permission(self.request, self):
            return qs
        return qs.filter(**self.active_filters)


def rooms_for(request, qs):
    p = request.query_params.copy()
    instant = timezone.localtime() if p.get("now") == "1" else None
    if instant:
        p.update(
            {
                "date": instant.date(),
                "start_time": instant.time(),
                "end_time": min(
                    instant.replace(tzinfo=None) + timedelta(seconds=1),
                    datetime.combine(instant.date(), time.max),
                ).time(),
            }
        )
    for field in ("floor", "floor__building", "capacity__gte"):
        if v := p.get(field):
            if not v.isdecimal():
                raise serializers.ValidationError("Некорректный числовой фильтр.")
            qs = qs.filter(**{field: int(v)})
    if search := p.get("q"):
        qs = qs.filter(
            Q(name__icontains=search)
            | Q(number__icontains=search)
            | Q(floor__building__name__icontains=search)
        )
    for eq in p.getlist("equipment"):
        if not eq.isdecimal():
            raise serializers.ValidationError("Некорректное оборудование.")
        qs = qs.filter(equipment=eq)
    for field in ("is_accessible", "has_air_conditioning"):
        if p.get(field) == "1":
            qs = qs.filter(**{field: True})
    if any(k in p for k in ("date", "start_time", "end_time", "free")):
        interval = Interval(data=p)
        interval.is_valid(raise_exception=True)
        d, s, e = (
            interval.validated_data[k] for k in ("date", "start_time", "end_time")
        )
        closed = (
            Q(floor__building__opening_time__gt=s)
            | Q(floor__building__closing_time__lt=e)
            | Q(opening_time__gt=s)
            | Q(closing_time__lt=e)
        )
        now = instant or timezone.localtime()
        past = d < now.date() or (d == now.date() and s < now.time())
        qs = qs.annotate(
            available=Case(
                When(closed, then=Value(False)),
                default=Value(False)
                if past
                else ~Exists(overlaps(d, s, e).filter(room_id=OuterRef("pk"))),
                output_field=BooleanField(),
            )
        )
        if p.get("free") == "1":
            qs = qs.filter(available=True)
    return qs.order_by("capacity", "id")


class Buildings(Catalog):
    queryset = Building.objects.all()
    serializer_class = BuildingData
    active_filters = {"is_active": True}

    @extend_schema(responses=FloorData(many=True))
    @action(detail=True)
    def floors(self, request, pk=None):
        return Response(
            FloorData(
                self.get_object().floors.filter(is_active=True).order_by("number"),
                many=True,
            ).data
        )


class Floors(Catalog):
    queryset = Floor.objects.all()
    serializer_class = FloorData
    active_filters = {"is_active": True, "building__is_active": True}

    @extend_schema(responses=RoomData(many=True))
    @action(detail=True)
    def rooms(self, request, pk=None):
        qs = rooms_for(
            request,
            self.get_object()
            .rooms.filter(is_active=True)
            .select_related("floor__building"),
        )
        return Response(RoomData(qs, many=True).data)

    @extend_schema(methods=["GET"], responses=Element(many=True))
    @extend_schema(
        methods=["PUT"], request=Element(many=True), responses=Element(many=True)
    )
    @action(detail=True, methods=["get", "put"])
    def map(self, request, pk=None):
        floor = self.get_object()
        if request.method == "PUT":
            serializer = Element(data=request.data, many=True)
            serializer.is_valid(raise_exception=True)
            with transaction.atomic():
                floor = Floor.objects.select_for_update().get(pk=floor.pk)
                rows = serializer.validated_data
                if any(
                    e.get("room")
                    and (e["room"].floor_id != floor.pk or e["type"] != "room")
                    for e in rows
                ):
                    raise serializers.ValidationError("Выберите аудиторию этого этажа.")
                floor.elements.all().delete()
                FloorMapElement.objects.bulk_create(
                    [FloorMapElement(floor=floor, **e) for e in rows]
                )
                floor.has_map = bool(rows)
                floor.save(update_fields=["has_map"])
        return Response(Element(floor.elements.all(), many=True).data)


class Rooms(Catalog):
    queryset = Room.objects.select_related("floor__building").prefetch_related(
        "equipment"
    )
    serializer_class = RoomData
    active_filters = {
        "is_active": True,
        "floor__building__is_active": True,
        "floor__is_active": True,
    }

    def get_queryset(self):
        qs = super().get_queryset()
        return (
            rooms_for(self.request, qs)
            if self.action in ("list", "availability")
            else qs
        )

    @extend_schema(parameters=[Interval], responses=Availability)
    @action(detail=True)
    def availability(self, request, pk=None):
        interval = Interval(data=request.query_params)
        interval.is_valid(raise_exception=True)
        return Response({"available": self.get_object().available})

    @extend_schema(responses=OccupiedSlot)
    @action(detail=True)
    def schedule(self, request, pk=None):
        raw = request.query_params.get("date", timezone.localdate())
        day = serializers.DateField().run_validation(raw)
        days = 7 if request.query_params.get("week") == "1" else 1
        return Response(
            self.get_object()
            .bookings.filter(
                status="active", date__range=(day, day + timedelta(days=days - 1))
            )
            .values("date", "start_time", "end_time")
        )


class Equipments(Catalog):
    queryset = Equipment.objects.all()
    active_filters = {}
    serializer_class = EquipmentData
