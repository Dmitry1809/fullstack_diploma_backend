from rest_framework.permissions import BasePermission


class IsAdminFlag(BasePermission):
    message = 'Доступ разрешён только администратору.'

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)
