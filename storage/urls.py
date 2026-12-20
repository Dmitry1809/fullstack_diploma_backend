# backend/storage/urls.py
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminUserViewSet,
    CsrfCookieView,
    LoginView,
    LogoutView,
    MeView,
    PublicShareDownloadView,
    RegisterView,
    StoredFileViewSet,
)

router = DefaultRouter()
router.register('files', StoredFileViewSet, basename='files')
router.register('admin/users', AdminUserViewSet, basename='admin-users')

urlpatterns = [
    path('auth/csrf/', CsrfCookieView.as_view()),
    path('auth/register/', RegisterView.as_view()),
    path('auth/login/', LoginView.as_view()),
    path('auth/logout/', LogoutView.as_view()),
    path('auth/me/', MeView.as_view()),
    path('share/<uuid:token>/', PublicShareDownloadView.as_view()),
    path('', include(router.urls)),
]
