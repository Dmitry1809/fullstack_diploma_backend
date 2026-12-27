# My Cloud — Backend

Серверная часть дипломного проекта **My Cloud** (облачное хранилище файлов)

## Локальная установка и запуск

### 1. Клонирование и виртуальное окружение

```bash
git clone https://github.com<ВАШ_ЛОГИН>/fullstack_diploma_backend.git backend
cd backend
python -m venv .venv
```

Установка зависимостей:

```bash
pip install -r requirements.txt
```

### 2. Подготовка PostgreSQL

Создайте базу данных `mycloud`:

```sql
CREATE DATABASE mycloud;
```

### 3. Переменные окружения

Все параметры вынесены в `mycloud/config.py` и читаются из переменных окружения.

### 4. Миграции и запуск сервера разработки

```bash
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

Миграция `0002_create_admin.py` автоматически создаёт пользователя `admin` (пароль `Admin1!`) 
с правами администратора. При собранном фронтенде приложение доступно по адресу `http://127.0.0.1:8000`.


## Развёртывание в продакшене (VPS Ubuntu + Gunicorn + Nginx)

1. **Клонирование репозиториев и сборка фронтенда:**
   ```bash
   mkdir -p /var/www/mycloud && cd /var/www/mycloud
   git clone https://github.com<ВАШ_ЛОГИН>/fullstack_diploma_backend.git backend
   git clone https://github.com<ВАШ_ЛОГИН>/fullstack_diploma_frontend.git frontend

   cd /var/www/mycloud/frontend
   npm ci && npm run build
   ```
   
2. **Установка зависимостей бэкенда и применение миграций:**
   ```bash
   cd /var/www/mycloud/backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt gunicorn

   mkdir -p /var/www/mycloud/storage_data
   set -a && source /var/www/mycloud/backend/.env && set +a
   python manage.py migrate
   chown -R www-data:www-data /var/www/mycloud
   ```
   
3. **Запуск Gunicorn через `systemd` (`/etc/systemd/system/mycloud.service`):**
   ```ini
   [Unit]
   Description=My Cloud Django Gunicorn Service
   After=network.target postgresql.service

   [Service]
   User=www-data
   Group=www-data
   WorkingDirectory=/var/www/mycloud/backend
   EnvironmentFile=/var/www/mycloud/backend/.env
   ExecStart=/var/www/mycloud/backend/.venv/bin/gunicorn --workers 3 --timeout 120 --bind 127.0.0.1:8000 mycloud.wsgi:application
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
   ```bash
   systemctl daemon-reload && systemctl enable --now mycloud
   ```
   
4. **Настройка Nginx (`/etc/nginx/sites-available/mycloud`):**
   ```nginx
   server {
       listen 80;
       server_name <ВАШ_IP_ИЛИ_ДОМЕН>;
       client_max_body_size 500M;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
           proxy_read_timeout 120s;
       }
   }
   ```
