import logging
import mimetypes
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import Count, Sum
from django.db.models.functions import Coalesce
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from mycloud import config
from .models import StoredFile, User
from .permissions import IsAdminFlag
from .serializers import (
    AdminUserSerializer,
    RegisterSerializer,
    StoredFileSerializer,
    UserSerializer,
)

logger = logging.getLogger('cloud')

def _safe_disk_path(relative_path: str) -> Path:
    parts = Path(relative_path).parts
    if not parts or Path(relative_path).is_absolute() or '..' in parts:
        raise DRFValidationError({'detail': 'Некорректный путь в хранилище.'})

    root_real = os.path.realpath(str(config.STORAGE_ROOT))
    candidate = os.path.join(root_real, *parts)
    if os.path.islink(candidate):
        raise DRFValidationError({'detail': 'Символические ссылки в хранилище запрещены.'})

    target_real = os.path.realpath(candidate)
    if os.path.commonpath([root_real, target_real]) != root_real:
        raise DRFValidationError({'detail': 'Попытка выхода за пределы хранилища.'})

    return Path(target_real)

def _stream_file(record: StoredFile, inline: bool = False):
    disk_path = _safe_disk_path(record.file_path)
    if not disk_path.is_file():
        logger.error('Файл отсутствует на диске: id=%s path=%s', record.id, disk_path)
        return Response(
            {'detail': 'Файл не найден на сервере.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    record.last_downloaded_at = timezone.now()
    record.save(update_fields=['last_downloaded_at'])

    content_type = (
        mimetypes.guess_type(record.original_name)[0] or 'application/octet-stream'
    )
    return FileResponse(
        disk_path.open('rb'),
        as_attachment=not inline,
        filename=record.original_name,
        content_type=content_type,
    )

@method_decorator(ensure_csrf_cookie, name='dispatch')
class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        logger.debug('Запрос профиля текущего пользователя: %s', request.user.username)
        return Response(UserSerializer(request.user).data)

@method_decorator(ensure_csrf_cookie, name='dispatch')
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning('Ошибка валидации при регистрации: %s', serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.save()
        _safe_disk_path(user.storage_path).mkdir(parents=True, exist_ok=True)
        login(request, user)
        logger.info('Зарегистрирован новый пользователь: %s (id=%s)', user.username, user.id)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

@method_decorator(ensure_csrf_cookie, name='dispatch')
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = str(request.data.get('username', '')).strip()
        password = str(request.data.get('password', ''))
        if not username or not password:
            return Response(
                {'detail': 'Введите логин и пароль.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not User.objects.filter(username=username).exists():
            logger.warning('Попытка входа с несуществующим логином: %s', username)
            return Response(
                {'detail': 'Пользователь с таким логином не найден.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user = authenticate(request, username=username, password=password)
        if user is None:
            logger.warning('Неверный пароль для пользователя: %s', username)
            return Response(
                {'detail': 'Неверный пароль.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request, user)
        logger.info('Вход выполнен: %s (admin=%s)', user.username, user.is_admin)
        return Response(UserSerializer(user).data)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logger.info('Выход пользователя: %s', request.user.username)
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)

class AdminUsersListView(APIView):
    permission_classes = [IsAuthenticated, IsAdminFlag]

    def get(self, request):
        queryset = User.objects.annotate(
            files_count=Count('files'),
            total_size=Coalesce(Sum('files__size'), 0),
        ).order_by('id')
        logger.debug('Администратор %s запросил список пользователей', request.user.username)
        return Response(AdminUserSerializer(queryset, many=True).data)

class AdminUserDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdminFlag]

    def patch(self, request, user_id: int):
        target = get_object_or_404(User, pk=user_id)
        if 'is_admin' not in request.data or not isinstance(request.data['is_admin'], bool):
            return Response(
                {'detail': 'Передайте булево поле is_admin.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        target.is_admin = request.data['is_admin']
        target.save(update_fields=['is_admin'])
        logger.info(
            'Администратор %s изменил is_admin=%s для %s',
            request.user.username,
            target.is_admin,
            target.username,
        )
        annotated = User.objects.annotate(
            files_count=Count('files'),
            total_size=Coalesce(Sum('files__size'), 0),
        ).get(pk=target.id)
        return Response(AdminUserSerializer(annotated).data)

    def delete(self, request, user_id: int):
        target = get_object_or_404(User, pk=user_id)
        if target.id == request.user.id:
            return Response(
                {'detail': 'Нельзя удалить собственную учётную запись.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        storage_dir = _safe_disk_path(target.storage_path)
        username = target.username
        target.delete()
        if storage_dir.exists():
            shutil.rmtree(storage_dir, ignore_errors=True)
        logger.info('Администратор %s удалил пользователя %s', request.user.username, username)
        return Response(status=status.HTTP_204_NO_CONTENT)
class FilesCollectionView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def _resolve_owner(self, request, raw_user_id):
        if raw_user_id in (None, ''):
            return request.user, None
        try:
            owner_id = int(raw_user_id)
        except ValueError:
            return None, Response(
                {'detail': 'Некорректный user_id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if owner_id != request.user.id and not request.user.is_admin:
            logger.warning(
                'Отказ в доступе: %s пытался открыть хранилище #%s',
                request.user.username,
                owner_id,
            )
            return None, Response(
                {'detail': 'Нет доступа к чужому хранилищу.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return get_object_or_404(User, pk=owner_id), None

    def get(self, request):
        owner, err = self._resolve_owner(request, request.query_params.get('user_id'))
        if err:
            return err
        files = StoredFile.objects.filter(owner=owner)
        logger.debug(
            'Запрос списка файлов: actor=%s owner=%s count=%s',
            request.user.username,
            owner.username,
            files.count(),
        )
        serializer = StoredFileSerializer(
            files,
            many=True,
            context={'request': request},
        )
        return Response(serializer.data)

    def post(self, request):
        owner, err = self._resolve_owner(request, request.data.get('user_id'))
        if err:
            return err

        upload = request.FILES.get('file')
        if not upload:
            return Response(
                {'detail': 'Файл не передан.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        comment = str(request.data.get('comment', '')).strip()
        suffix = Path(upload.name).suffix[:32]
        unique_filename = f'{uuid.uuid4().hex}{suffix}'
        rel_path = f'{owner.storage_path}/{unique_filename}'
        disk_path = _safe_disk_path(rel_path)
        disk_path.parent.mkdir(parents=True, exist_ok=True)

        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=disk_path.parent,
                prefix='.upload_',
                suffix='.tmp',
                delete=False,
            ) as tmp_file:
                temp_path = Path(tmp_file.name)
                for chunk in upload.chunks():
                    tmp_file.write(chunk)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())

            with transaction.atomic():
                record = StoredFile.objects.create(
                    owner=owner,
                    original_name=Path(upload.name).name,
                    size=upload.size,
                    comment=comment,
                    file_path=rel_path,
                )
                os.replace(temp_path, disk_path)
                temp_path = None
        except OSError as exc:
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)
            if disk_path.exists():
                disk_path.unlink(missing_ok=True)
            logger.error(
                'Ошибка ввода-вывода при сохранении файла (%s): %s',
                upload.name,
                exc,
            )
            return Response(
                {'detail': 'Ошибка сохранения файла на сервере.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        except Exception as exc:
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)
            if disk_path.exists():
                disk_path.unlink(missing_ok=True)
            logger.error(
                'Непредвиденная ошибка при загрузке файла (%s): %s',
                upload.name,
                exc,
            )
            return Response(
                {'detail': 'Не удалось завершить загрузку файла.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        logger.info(
            'Загружен файл id=%s (%s) в хранилище %s',
            record.id,
            record.original_name,
            owner.username,
        )
        serializer = StoredFileSerializer(record, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class FileDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_authorized_file(self, request, file_id: int):
        record = get_object_or_404(StoredFile, pk=file_id)
        if record.owner_id != request.user.id and not request.user.is_admin:
            logger.warning(
                'Отказ в доступе к файлу id=%s для %s',
                file_id,
                request.user.username,
            )
            return None, Response(
                {'detail': 'Нет доступа к этому файлу.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return record, None

    def patch(self, request, file_id: int):
        record, err = self._get_authorized_file(request, file_id)
        if err:
            return err

        updated_fields = []
        if 'original_name' in request.data:
            new_name = Path(str(request.data['original_name']).strip()).name
            if not new_name:
                return Response(
                    {'detail': 'Имя файла не может быть пустым.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            record.original_name = new_name
            updated_fields.append('original_name')

        if 'comment' in request.data:
            record.comment = str(request.data['comment']).strip()
            updated_fields.append('comment')

        if not updated_fields:
            return Response(
                {'detail': 'Нет полей для обновления.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        record.save(update_fields=updated_fields)
        logger.info(
            'Обновлён файл id=%s поля=%s пользователем %s',
            record.id,
            updated_fields,
            request.user.username,
        )
        serializer = StoredFileSerializer(record, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, file_id: int):
        record, err = self._get_authorized_file(request, file_id)
        if err:
            return err

        disk_path = _safe_disk_path(record.file_path)
        record.delete()
        if disk_path.exists():
            disk_path.unlink()
        logger.info('Удалён файл id=%s пользователем %s', file_id, request.user.username)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FileDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id: int):
        record = get_object_or_404(StoredFile, pk=file_id)
        if record.owner_id != request.user.id and not request.user.is_admin:
            logger.warning(
                'Отказ в скачивании файла id=%s для %s',
                file_id,
                request.user.username,
            )
            return Response(
                {'detail': 'Нет доступа к этому файлу.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        inline = request.query_params.get('inline') == '1'
        logger.info(
            'Скачивание файла id=%s (inline=%s) пользователем %s',
            record.id,
            inline,
            request.user.username,
        )
        return _stream_file(record, inline=inline)


class PublicFileDownloadView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, token: str):
        record = get_object_or_404(StoredFile, public_token=token)
        logger.info('Скачивание файла id=%s по публичной ссылке', record.id)
        return _stream_file(record, inline=False)


@ensure_csrf_cookie
def spa_index(request):
    index_file = config.FRONTEND_DIST_DIR / 'index.html'
    if not index_file.exists():
        return HttpResponse(
            'Сборка фронтенда не найдена. Выполните npm run build в каталоге frontend.',
            status=503,
            content_type='text/plain; charset=utf-8',
        )
    return HttpResponse(
        index_file.read_text(encoding='utf-8'),
        content_type='text/html; charset=utf-8',
    )
