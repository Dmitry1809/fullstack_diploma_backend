# My Cloud — Backend

Серверная часть дипломного проекта **My Cloud** (облачное хранилище файлов)

## Установка и запуск

### 1. Клонирование и виртуальное окружение

```bash
git clone <URL_РЕПОЗИТОРИЯ_BACKEND> backend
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

Все параметры вынесены в `mycloud/config.py` и читаются из переменных окружения (при необходимости
их можно задать в терминале или поменять значения по умолчанию в `mycloud/config.py`)

### 4. Миграции и запуск сервера

```bash
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

Миграция `0002_create_admin.py` автоматически создаёт учётную запись администратора:

- **Логин:** `admin`
- **Пароль:** `Admin1!`

После сборки фронтенда приложение доступно по адресу `http://127.0.0.1:8000`.