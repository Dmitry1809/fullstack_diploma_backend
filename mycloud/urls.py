from django.urls import include, path, re_path
from cloud.views import spa_index

urlpatterns = [
    path('api/', include('cloud.urls')),
    re_path(r'^(?!api/|assets/).*$', spa_index),
]
