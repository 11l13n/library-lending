from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Создаёт группу менеджеров выдач и добавляет указанных сотрудников."

    def add_arguments(self, parser):
        parser.add_argument("usernames", nargs="*")

    @transaction.atomic
    def handle(self, *args, **options):
        users = get_user_model().objects.in_bulk(
            options["usernames"], field_name="username",
        )
        for username in options["usernames"]:
            if username not in users or not users[username].is_staff:
                raise CommandError(f"Сотрудник {username!r} не найден.")
        codenames = ("view_loan", "change_loan", "cancel_loan")
        permissions = list(Permission.objects.filter(
            content_type__app_label="loans", content_type__model="loan",
            codename__in=codenames,
        ))
        if len(permissions) != len(codenames):
            raise CommandError(
                "Сначала примените миграции: manage.py migrate.",
            )
        group, _ = Group.objects.get_or_create(name="Менеджеры выдач")
        group.permissions.add(*permissions)
        group.user_set.add(*users.values())
        self.stdout.write(self.style.SUCCESS(
            f"Группа настроена: {group.name}.",
        ))
