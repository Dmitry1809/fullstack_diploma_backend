from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import StoredFile, User
from .validators import (
    validate_email_value,
    validate_password_value,
    validate_username_value,
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'full_name', 'email', 'is_admin']

class AdminUserSerializer(serializers.ModelSerializer):
    files_count = serializers.IntegerField(read_only=True)
    total_size = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'full_name', 'email', 'is_admin', 'files_count', 'total_size']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'full_name', 'email', 'password']

    def validate_username(self, value: str) -> str:
        try:
            return validate_username_value(value.strip())
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0]) from exc

    def validate_full_name(self, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise serializers.ValidationError('Укажите полное имя.')
        return trimmed

    def validate_email(self, value: str) -> str:
        try:
            return validate_email_value(value.strip())
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0]) from exc

    def validate_password(self, value: str) -> str:
        try:
            return validate_password_value(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0]) from exc

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

class StoredFileSerializer(serializers.ModelSerializer):
    share_url = serializers.SerializerMethodField()

    class Meta:
        model = StoredFile
        fields = [
            'id',
            'original_name',
            'comment',
            'size',
            'uploaded_at',
            'last_downloaded_at',
            'public_token',
            'share_url',
        ]
        read_only_fields = [
            'id',
            'size',
            'uploaded_at',
            'last_downloaded_at',
            'public_token',
            'share_url',
        ]

    def get_share_url(self, obj: StoredFile) -> str:
        relative_url = f'/api/public/{obj.public_token}/'
        request = self.context.get('request')
        if request is not None:
            return request.build_absolute_uri(relative_url)
        return relative_url

