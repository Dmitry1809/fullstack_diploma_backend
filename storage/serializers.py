import re
from django.contrib.auth import authenticate
from django.db.models import Sum
from rest_framework import serializers
from .models import StoredFile, User

USERNAME_RE = re.compile(r'^[a-zA-Z][a-zA-Z0-9]{3,19}$')
PASSWORD_RE = re.compile(r'^(?=.*[A-Z])(?=.*\d)(?=.*[^a-zA-Z0-9]).{6,}$')


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'full_name', 'email', 'password')

    def validate_username(self, value):
        if not USERNAME_RE.match(value):
            raise serializers.ValidationError(
                'Логин: только латиница и цифры, первый символ — буква, длина 4–20 символов.'
            )
        return value

    def validate_password(self, value):
        if not PASSWORD_RE.match(value):
            raise serializers.ValidationError(
                'Пароль: минимум 6 символов, хотя бы одна заглавная буква, цифра и спецсимвол.'
            )
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            full_name=validated_data.get('full_name', ''),
            password=validated_data['password'],
        )


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs['username'], password=attrs['password'])
        if not user:
            raise serializers.ValidationError('Неверный логин или пароль.')
        attrs['user'] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    files_count = serializers.SerializerMethodField()
    total_size = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'full_name',
            'email',
            'is_admin',
            'storage_folder',
            'files_count',
            'total_size',
        )
        read_only_fields = ('id', 'username', 'email', 'storage_folder', 'files_count', 'total_size')

    def get_files_count(self, obj):
        return obj.files.count()

    def get_total_size(self, obj):
        return obj.files.aggregate(total=Sum('size'))['total'] or 0


class StoredFileSerializer(serializers.ModelSerializer):
    share_url = serializers.SerializerMethodField()

    class Meta:
        model = StoredFile
        fields = (
            'id',
            'owner',
            'original_name',
            'comment',
            'size',
            'uploaded_at',
            'last_downloaded_at',
            'share_token',
            'share_url',
        )
        read_only_fields = ('id', 'owner', 'size', 'uploaded_at', 'last_downloaded_at', 'share_token', 'share_url')

    def get_share_url(self, obj):
        request = self.context.get('request')
        path = f'/api/share/{obj.share_token}/'
        return request.build_absolute_uri(path) if request else path


class StoredFileUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoredFile
        fields = ('file', 'comment')
