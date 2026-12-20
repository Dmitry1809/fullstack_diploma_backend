from django.contrib.auth.hashers import make_password
from django.db import migrations
from mycloud import config


def create_default_admin(apps, schema_editor):
    User = apps.get_model('cloud', 'User')
    if not User.objects.filter(username=config.DEFAULT_ADMIN_USERNAME).exists():
        storage_path = 'users/admin-root'
        (config.STORAGE_ROOT / storage_path).mkdir(parents=True, exist_ok=True)
        User.objects.create(
            username=config.DEFAULT_ADMIN_USERNAME,
            full_name=config.DEFAULT_ADMIN_FULL_NAME,
            email=config.DEFAULT_ADMIN_EMAIL,
            password=make_password(config.DEFAULT_ADMIN_PASSWORD),
            is_admin=True,
            storage_path=storage_path,
        )


def remove_default_admin(apps, schema_editor):
    User = apps.get_model('cloud', 'User')
    User.objects.filter(username=config.DEFAULT_ADMIN_USERNAME).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('cloud', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_default_admin, remove_default_admin),
    ]
