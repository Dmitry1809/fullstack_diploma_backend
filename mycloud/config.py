import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'dev-mycloud-secret-key-change-in-prod')
DEBUG = os.getenv('DJANGO_DEBUG', '1') == '1'
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')
    if host.strip()
]

DB_CONFIG = {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': os.getenv('POSTGRES_DB', 'mycloud'),
    'USER': os.getenv('POSTGRES_USER', 'postgres'),
    'PASSWORD': os.getenv('POSTGRES_PASSWORD', 'postgres'),
    'HOST': os.getenv('POSTGRES_HOST', '127.0.0.1'),
    'PORT': os.getenv('POSTGRES_PORT', '5432'),
}

STORAGE_ROOT = Path(os.getenv('MYCLOUD_STORAGE_ROOT', str(BASE_DIR / 'storage_data'))).resolve()
FRONTEND_DIST_DIR = Path(
    os.getenv('MYCLOUD_FRONTEND_DIST', str(PROJECT_ROOT / 'frontend' / 'dist'))
).resolve()

DEFAULT_ADMIN_USERNAME = os.getenv('MYCLOUD_ADMIN_USERNAME', 'admin')
DEFAULT_ADMIN_FULL_NAME = os.getenv('MYCLOUD_ADMIN_FULL_NAME', 'Administrator')
DEFAULT_ADMIN_EMAIL = os.getenv('MYCLOUD_ADMIN_EMAIL', 'admin@example.com')
DEFAULT_ADMIN_PASSWORD = os.getenv('MYCLOUD_ADMIN_PASSWORD', 'Admin1!')

LOG_LEVEL = os.getenv('MYCLOUD_LOG_LEVEL', 'DEBUG')
