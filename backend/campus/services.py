from datetime import datetime
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from .models import Booking, Room, User


class Conflict(APIException):
    status_code = 409


def staff(user):
    return (
        user.is_authenticated
        and user.is_active
        and user.approval_status == "approved"
        and user.role in ("manager", "admin")
    )


def unfinished(now):
    return Q(date__gt=now.date()) | Q(date=now.date(), end_time__gt=now.time())


def overlaps(day, start, end):
    return Booking.objects.filter(
        status="active", date=day, start_time__lt=end, end_time__gt=start
    )


@transaction.atomic
def reserve(actor, values, existing=None, cancel=False):
    # Ownership and room are immutable when rescheduling. Every writer locks in this order.
    owner = User.objects.select_for_update().get(
        pk=existing.user_id if existing else values.get("user", actor).pk
    )
    room = Room.objects.select_for_update().get(
        pk=existing.room_id if existing else values["room"].pk
    )
    if existing:
        existing = Booking.objects.select_for_update().get(pk=existing.pk)
    if owner.pk != actor.pk and not staff(actor):
        raise PermissionDenied("Нет доступа к этой записи.")
    now = timezone.localtime()
    if existing and (
        existing.status != "active"
        or datetime.combine(existing.date, existing.end_time)
        <= now.replace(tzinfo=None)
    ):
        raise Conflict("Бронирование уже завершено или отменено.")
    if cancel:
        existing.status, existing.cancelled_by, existing.cancelled_at = (
            "cancelled",
            actor,
            now,
        )
        existing.save()
        return existing
    if existing and not staff(actor):
        raise PermissionDenied("Перенос доступен диспетчеру.")
    if owner.approval_status != "approved" or not owner.is_active:
        raise PermissionDenied("Для бронирования требуется подтверждённый аккаунт.")
    if not (room.is_active and room.floor.is_active and room.floor.building.is_active):
        raise ValidationError("Помещение в архиве.")
    item = existing or Booking(user=owner, room=room, created_by=actor)
    for field in ("date", "start_time", "end_time", "event_name", "description"):
        if field in values:
            setattr(item, field, values[field])
    day, start, end = item.date, item.start_time, item.end_time
    opens, closes = room.hours
    if not opens <= start < end <= closes:
        raise ValidationError("Проверьте порядок времени и часы работы.")
    if datetime.combine(day, start) < now.replace(tzinfo=None):
        raise ValidationError("Выберите время в будущем.")
    if overlaps(day, start, end).filter(room=room).exclude(pk=item.pk).exists():
        raise Conflict("Время уже занято. Выберите другой интервал в расписании.")
    if (
        owner.bookings.filter(unfinished(now), status="active")
        .exclude(pk=item.pk)
        .count()
        >= 3
    ):
        raise Conflict("Достигнут лимит трёх бронирований.")
    item.save()
    return item
