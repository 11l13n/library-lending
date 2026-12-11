from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    id = models.AutoField(primary_key=True)
    display_name = models.CharField("имя для отображения", max_length=150,
                                    blank=True)

    class Meta(AbstractUser.Meta):
        # Сохраняет ID, пароли, группы и ссылки журнала админки из ПР11.
        db_table = "auth_user"
        swappable = "AUTH_USER_MODEL"

    def __str__(self):
        return self.display_name or self.username
