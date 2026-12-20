import uuid
from pathlib import Path
from django.contrib.auth.models import AbstractUser
from django.db import models


def user_file_path(instance, filename):
    ext = Path(filename).suffix.lower()
    return f'user_{instance.owner_id}/{uuid.uuid4().hex}{ext}'


class User(AbstractUser):
    full_name = models.CharField('Полное имя', max_length=150, blank=True)
    email = models.EmailField('Email', unique=True)
    is_admin = models.BooleanField('Администратор хранилища', default=False)

    REQUIRED_FIELDS = ['email']

    @property
    def storage_folder(self):
        return f'user_{self.id}'


class StoredFile(models.Model):
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='files',
        verbose_name='Владелец',
    )
    original_name = models.CharField('Имя файла', max_length=255)
    comment = models.TextField('Комментарий', blank=True, default='')
    file = models.FileField('Файл', upload_to=user_file_path)
    size = models.PositiveBigIntegerField('Размер (байт)', default=0)
    uploaded_at = models.DateTimeField('Дата загрузки', auto_now_add=True)
    last_downloaded_at = models.DateTimeField('Последнее скачивание', null=True, blank=True)
    share_token = models.UUIDField('Токен публичной ссылки', default=uuid.uuid4, unique=True, editable=False)

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Файл'
        verbose_name_plural = 'Файлы'

    def __str__(self):
        return f'{self.original_name} ({self.owner.username})'
