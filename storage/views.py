import uuid
from django.contrib.auth import login, logout
from django.http import FileResponse, Http404
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import StoredFile, User
from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    StoredFileSerializer,
    StoredFileUploadSerializer,
    UserSerializer,
)


def is_storage_admin(user):
    return bool(user and user.is_authenticated and (user.is_admin or user.is_superuser))


class IsStorageAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_storage_admin(request.user)


class CsrfCookieView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({'csrfToken': get_token(request)})


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        login(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class AdminUserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by('id')
    serializer_class = UserSerializer
    permission_classes = [IsStorageAdmin]
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user.id == request.user.id:
            return Response(
                {'detail': 'Нельзя удалить собственную учётную запись.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        for item in user.files.all():
            item.file.delete(save=False)
        return super().destroy(request, *args, **kwargs)


class StoredFileViewSet(viewsets.ModelViewSet):
    serializer_class = StoredFileSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        qs = StoredFile.objects.select_related('owner')
        user_id = self.request.query_params.get('user_id')
        if is_storage_admin(self.request.user):
            if user_id:
                return qs.filter(owner_id=user_id)
            return qs
        return qs.filter(owner=self.request.user)

    def create(self, request, *args, **kwargs):
        upload_serializer = StoredFileUploadSerializer(data=request.data)
        upload_serializer.is_valid(raise_exception=True)
        uploaded = upload_serializer.validated_data['file']
        comment = upload_serializer.validated_data.get('comment', '')
        record = StoredFile.objects.create(
            owner=request.user,
            original_name=uploaded.name,
            comment=comment,
            file=uploaded,
            size=uploaded.size,
        )
        return Response(
            StoredFileSerializer(record, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        if 'original_name' in request.data:
            new_name = str(request.data['original_name']).strip()
            if not new_name:
                return Response({'original_name': ['Имя файла не может быть пустым.']}, status=400)
            instance.original_name = new_name
        if 'comment' in request.data:
            instance.comment = str(request.data['comment'])
        instance.save(update_fields=['original_name', 'comment'])
        return Response(StoredFileSerializer(instance, context={'request': request}).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.file.delete(save=False)
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        instance = self.get_object()
        instance.last_downloaded_at = timezone.now()
        instance.save(update_fields=['last_downloaded_at'])
        return FileResponse(
            instance.file.open('rb'),
            as_attachment=True,
            filename=instance.original_name,
        )

    @action(detail=True, methods=['post'])
    def regenerate_share(self, request, pk=None):
        instance = self.get_object()
        instance.share_token = uuid.uuid4()
        instance.save(update_fields=['share_token'])
        return Response(StoredFileSerializer(instance, context={'request': request}).data)


class PublicShareDownloadView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, token):
        try:
            instance = get_object_or_404(StoredFile, share_token=token)
        except ValueError as exc:
            raise Http404 from exc
        instance.last_downloaded_at = timezone.now()
        instance.save(update_fields=['last_downloaded_at'])
        return FileResponse(
            instance.file.open('rb'),
            as_attachment=True,
            filename=instance.original_name,
        )
