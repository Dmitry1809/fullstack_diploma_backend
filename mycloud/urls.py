from django.urls import include, path, re_path
from django.views.static import serve
from cloud.views import spa_index
from mycloud import config

urlpatterns = [
    path('api/', include('cloud.urls')),
    re_path(
        r'^assets/(?P<path>.*)$',
        serve,
        {'document_root': config.FRONTEND_DIST_DIR / 'assets'},
    ),
    re_path(r'^(?!api/|assets/).*$', spa_index),
]
