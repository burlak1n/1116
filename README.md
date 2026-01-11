# Experiment Planning

Веб-приложение для отработки навыков построения студентами эмпирических моделей показателей работы систем.

## Описание

Тренажер имеет 3 режима прохождения:
- Тренировочный режим
- Тренировочный режим с усложненным вариантом
- Контрольный режим (открывать и завершать может только администратор)

## Стек технологий

**GUI:** HTML + CSS (Tailwind CSS) + JavaScript (Chart.js, SweetAlert2);

**Документация:** Sphinx;

**Сбор и анализ данных:** Python (Django);

**База данных:** PostgreSQL.

## Технологии

- **Backend**: Django
- **База данных**: PostgreSQL (psycopg2)
- **Веб-сервер**: Nginx (production), Gunicorn (production)
- **Контейнеризация**: Docker, Docker Compose
- **Документация**: Sphinx
- **Тестирование**: pytest, pytest-django
- **Линтинг и форматирование**: ruff, black

## Требования

- Docker 20.10+
- Docker Compose 2.0+
- Python 3.13+ (для локальной разработки)
- [uv](https://docs.astral.sh/uv/) (для локальной разработки)
- Файл `.env.dependencies` с необходимыми переменными окружения

## Запуск проекта

### Development

Для запуска проекта в режиме разработки:

```bash
docker-compose -f docker-compose.dev.yml up --build -d
```

После успешного запуска приложение доступно по адресам:
- Домашняя страница: [http://localhost:8000/](http://localhost:8000/)
- Административная панель: [http://localhost:8000/admin/](http://localhost:8000/admin/)

### Production

Выполните следующую команду:

```bash
docker-compose up --build -d
```

## Переменные окружения

Проект использует файл `.env.dependencies` для настройки переменных окружения. Убедитесь, что файл создан и содержит необходимые параметры:
- `SECRET_KEY` - секретный ключ Django (минимум 50 символов, см. `SECURITY_SETUP.md`)
- `DEBUG` - режим отладки (False для production)
- Настройки PostgreSQL
- Настройки для SSL-сертификатов (для production)

⚠️ **Важно для production:** Перед развертыванием обязательно прочитайте `SECURITY_SETUP.md` и настройте безопасность!

## Локальная разработка без Docker

Для локальной разработки с использованием `uv`:

```bash
cd backend

# Установка зависимостей
uv sync

# Запуск сервера разработки
uv run python manage.py runserver

# Запуск тестов
uv run pytest

# Форматирование кода
uv run black .

# Линтинг
uv run ruff check .
```

## Тестирование

Для запуска тестов внутри контейнера:

```bash
docker exec web_app-web-1 uv run pytest
```

Для запуска тестов локально:

```bash
cd backend
uv run pytest
```

## Генерация документации

Для ручной генерации документации внутри контейнера приложения:

```bash
docker exec web_app-web-1 uv run make html
```

Для локальной генерации:

```bash
cd backend
uv run --extra docs make html
```

После генерации откройте файл в браузере:
```
backend/docs/_build/index.html
```

## Управление зависимостями

Проект использует `uv` для управления зависимостями. Файл `pyproject.toml` содержит все зависимости проекта.

### Добавление новой зависимости

```bash
# Production зависимость
uv add package-name

# Development зависимость
uv add --dev package-name

# Documentation зависимость
uv add --group docs package-name
```

### Обновление зависимостей

```bash
# Обновить все зависимости
uv lock --upgrade

# Обновить конкретный пакет
uv lock --upgrade-package package-name
```
