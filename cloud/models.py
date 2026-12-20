import secrets
import uuid
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


def generate_storage_path() -> str:
    return f'users/{uuid.uuid4().hex}'


def generate_public_token() -> str:
    return secrets.token_urlsafe(24)


class UserManager(BaseUserManager):
    def create_user(self, username: str, email: str, full_name: str, password: str, **extra_fields):
        if not username:
            raise ValueError('Логин обязателен.')
        user = self.model(
            username=username,
            email=self.normalize_email(email),
            full_name=full_name,
            storage_path=extra_fields.pop('storage_path', generate_storage_path()),
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username: str, email: str, full_name: str, password: str, **extra_fields):
        extra_fields.setdefault('is_admin', True)
        return self.create_user(username, email, full_name, password, **extra_fields)


class User(AbstractBaseUser):
    username = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    is_admin = models.BooleanField(default=False)
    storage_path = models.CharField(max_length=255, unique=True, default=generate_storage_path)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'full_name']

    class Meta:
        db_table = 'cloud_users'


class StoredFile(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='files')
    original_name = models.CharField(max_length=255)
    size = models.BigIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)
    last_downloaded_at = models.DateTimeField(null=True, blank=True)
    comment = models.TextField(blank=True, default='')
    file_path = models.CharField(max_length=512, unique=True)
    public_token = models.CharField(max_length=64, unique=True, default=generate_public_token)

    class Meta:
        db_table = 'cloud_files'
        ordering = ['-uploaded_at']
