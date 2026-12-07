from getpass import getpass
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from campus.models import User


class Command(BaseCommand):
    help = "Создать подтверждённого администратора Campus Space"

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, username, **options):
        if User.objects.filter(username=username).exists():
            raise CommandError("Логин занят.")
        password = getpass("Новый пароль: ")
        validate_password(password)
        if password != getpass("Повторите пароль: "):
            raise CommandError("Введены разные пароли.")
        User.objects.create_user(
            username, password=password, role="admin", approval_status="approved"
        )
