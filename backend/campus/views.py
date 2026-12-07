from drf_spectacular.utils import extend_schema
from .schema import Organizer, Statistics, HealthData
from django.db import connection, transaction
from django.db.models import Count
from rest_framework import viewsets, mixins
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .catalog import IsAdmin
from .models import Booking, User, Room, Building
from .serializers import BookingData, Member
from .services import reserve, staff


class Bookings(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = BookingData
    http_method_names = ["get", "post", "patch", "head", "options"]
    queryset = Booking.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        qs = Booking.objects.select_related("room", "user")
        return (
            qs
            if staff(self.request.user) and self.request.query_params.get("all") == "1"
            else qs.filter(user=self.request.user)
        )

    def perform_create(self, serializer):
        serializer.instance = reserve(self.request.user, serializer.validated_data)

    def perform_update(self, serializer):
        if {"room", "user"} & serializer.validated_data.keys():
            raise ValidationError("При переносе сохраняются аудитория и организатор.")
        serializer.instance = reserve(
            self.request.user, serializer.validated_data, serializer.instance
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return Response(
            BookingData(reserve(request.user, {}, self.get_object(), cancel=True)).data
        )


class Members(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = Member
    queryset = User.objects.order_by("username")
    permission_classes = [IsAdmin]

    @transaction.atomic
    def perform_update(self, serializer):
        admins = list(
            User.objects.select_for_update()
            .filter(role="admin", approval_status="approved", is_active=True)
            .order_by("pk")
        )
        user = User.objects.select_for_update().get(pk=serializer.instance.pk)
        data = serializer.validated_data
        if (
            len(admins) == 1
            and admins[0].pk == user.pk
            and (
                data.get("role", "admin") != "admin"
                or not data.get("is_active", True)
                or data.get("approval_status", "approved") != "approved"
            )
        ):
            raise ValidationError(
                "В системе должен остаться действующий администратор."
            )
        serializer.instance = user
        serializer.save()


@extend_schema(responses=Organizer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def organizers(request):
    if not staff(request.user):
        raise PermissionDenied()
    return Response(
        User.objects.filter(is_active=True, approval_status="approved")
        .order_by("username")
        .values("id", "username")
    )


@extend_schema(responses=Statistics)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def statistics(request):
    if not staff(request.user):
        raise PermissionDenied()
    return Response(
        {
            "rooms": Room.objects.filter(is_active=True).count(),
            "buildings": Building.objects.filter(is_active=True).count(),
            "by_room": list(
                Booking.objects.filter(status="active")
                .values("room__name")
                .annotate(total=Count("id"))
                .order_by("-total")
            ),
        }
    )


@extend_schema(responses=HealthData)
@api_view(["GET"])
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response({"status": "ok"})
