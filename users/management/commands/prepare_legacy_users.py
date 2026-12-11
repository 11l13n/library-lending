from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.recorder import MigrationRecorder


class Command(BaseCommand):
    help = "Подготавливает базу ПР11 к миграции на модель users.User."

    @transaction.atomic
    def handle(self, *args, **options):
        recorder = MigrationRecorder(connection)
        applied = recorder.applied_migrations()
        if ("users", "0001_initial") in applied:
            self.stdout.write("Модель пользователей уже подготовлена.")
            return
        tables = set(connection.introspection.table_names())
        if "auth_user" not in tables:
            self.stdout.write(
                "Старой таблицы пользователей нет. Выполните migrate.",
            )
            return
        required_tables = {"auth_user_groups", "auth_user_user_permissions"}
        if (not required_tables <= tables
                or ("auth", "0012_alter_user_first_name_max_length")
                not in applied):
            raise CommandError(
                "База пользователей не соответствует схеме ПР11.",
            )
        # users.0001 описывает те же таблицы, которые уже создал auth.
        recorder.record_applied("users", "0001_initial")
        self.stdout.write(self.style.SUCCESS(
            "База ПР11 подготовлена к migrate.",
        ))
