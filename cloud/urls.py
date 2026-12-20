from django.urls import path
from . import views

urlpatterns = [
    path('auth/me/', views.MeView.as_view()),
    path('auth/register/', views.RegisterView.as_view()),
    path('auth/login/', views.LoginView.as_view()),
    path('auth/logout/', views.LogoutView.as_view()),
    path('admin/users/', views.AdminUsersListView.as_view()),
    path('admin/users/<int:user_id>/', views.AdminUserDetailView.as_view()),
    path('files/', views.FilesCollectionView.as_view()),
    path('files/<int:file_id>/', views.FileDetailView.as_view()),
    path('files/<int:file_id>/download/', views.FileDownloadView.as_view()),
    path('public/<str:token>/', views.PublicFileDownloadView.as_view()),
]
