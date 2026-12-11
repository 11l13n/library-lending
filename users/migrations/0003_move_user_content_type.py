from django.db import migrations


def move_content_type(apps, schema_editor):
    content_types = apps.get_model("contenttypes", "ContentType").objects.using(
        schema_editor.connection.alias,
    )
    content_types.filter(app_label="auth", model="user").update(
        app_label="users",
    )


class Migration(migrations.Migration):
    dependencies = [("users", "0002_user_display_name")]
    operations = [migrations.RunPython(move_content_type)]
