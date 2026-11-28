# Accii Backend — Агрегатор акций и новинок

Бэкенд на **Django 5 / Django REST Framework (DRF)** с парсингом Telegram-каналов, автоматической классификацией через **Qwen3:8b** (Ollama), фильтрацией по категориям и регионам, поддержкой Docker и интеграцией с фронтендом на Vercel.

---

## 🚀 Архитектура и стек

* **Язык & Фреймворк**: Python 3.12+ / Django + Django REST Framework (DRF)
* **Классификатор (AI/NLP)**: Qwen3:8b через Ollama API (с устойчивым regex/keyword fallback, если Ollama выключена)
* **Парсер источников**: Автоматический скрейпер публичных Telegram-каналов (`https://t.me/s/<channel>`), не требующий ключей API или номеров телефонов
* **База данных**: PostgreSQL (в Docker) / SQLite (для быстрого локального запуска)
* **Очереди & Фоновые задачи**: Celery + Celery Beat + Redis
* **CORS**: Настроен для доступа с фронтенда на Vercel (`django-cors-headers`)
* **API Документация**: OpenAPI 3.0 / Swagger UI (`/api/docs/`) и Redoc (`/api/redoc/`)

---

## 📁 Структура проекта

```
accii/
├── config/                 # Основные настройки проекта Django (settings, urls, celery)
├── main/                   # Основное приложение
│   ├── models.py           # Модели: Promotion, Category, Region, Tag, TelegramChannel
│   ├── serializers.py      # DRF Сериализаторы
│   ├── views.py            # API ViewSets для фронтенда
│   ├── filters.py          # Фильтры django-filter (категории, регионы, теги)
│   ├── admin.py            # Настройка админки Django
│   ├── tasks.py            # Задачи Celery для парсинга по расписанию
│   ├── services/
│   │   ├── classifier.py   # Классификатор на базе Qwen3:8b (Ollama)
│   │   └── telegram_parser.py # Парсер постов Telegram
│   └── management/commands/
│       └── seed_data.py    # Команда начального наполнения данными
├── Dockerfile              # Сборка контейнера
├── docker-compose.yml      # Оркестрация: web, db, redis, celery_worker, celery_beat
├── requirements.txt        # Зависимости Python
└── .env                    # Переменные окружения
```

---

## ⚡ Быстрый запуск в Docker

1. Убедитесь, что запущен Docker Desktop.
2. Поднимите все сервисы:
   ```bash
   docker-compose up --build -d
   ```
3. Примените миграции и создайте суперпользователя:
   ```bash
   docker-compose exec web python manage.py migrate
   docker-compose exec web python manage.py createsuperuser
   ```
4. Наполните базу стартовыми категориями, регионами и тестовыми акциями:
   ```bash
   docker-compose exec web python manage.py seed_data
   ```

---

## 🤖 Подключение Qwen3:8b (Ollama)

1. Убедитесь, что на вашей локальной машине запущен Ollama:
   ```bash
   ollama run qwen3:8b
   ```
2. В файле `.env` указано:
   * Для Docker: `OLLAMA_BASE_URL=http://host.docker.internal:11434`
   * Для локального запуска: `OLLAMA_BASE_URL=http://localhost:11434`
3. Если Ollama временно недоступна, встроенный fallback-алгоритм автоматически распределит посты по ключевым словам ("бургер", "видеокарта", "1+1", "скидка"), поэтому бэкенд никогда не упадет.

---

## 🌐 API эндпоинты (для фронтенда на Vercel)

Интерактивная документация Swagger доступна по адресу:  
👉 **http://localhost:8000/api/docs/**

### 1. Акции (`/api/v1/promotions/`)
* **Фильтрация по категории**: `GET /api/v1/promotions/?category=eda` (или `category=gadgets`)
* **Фильтрация по региону**: `GET /api/v1/promotions/?region=almaty` (или `region=moscow`)
* **Фильтрация по тегу**: `GET /api/v1/promotions/?tag=skidka` (или `tag=novoe`, `tag=1-1`)
* **Поиск**: `GET /api/v1/promotions/?search=бургер`
* **Только со скидкой**: `GET /api/v1/promotions/?has_discount=true`
* **Комбинированный запрос**:
  ```
  GET /api/v1/promotions/?category=eda&region=almaty&tag=skidka&ordering=-published_at
  ```

### 2. Справочники
* `GET /api/v1/categories/` — список категорий (с количеством активных акций)
* `GET /api/v1/regions/` — список городов/регионов
* `GET /api/v1/tags/` — список тегов

### 3. Управление каналами & ручной запуск
* `POST /api/v1/channels/{id}/parse/` — принудительный запуск парсинга канала
