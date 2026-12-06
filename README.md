# CS2 Market Parser

Автоматизированный асинхронный пайплайн для сбора, дедупликации и аналитики исторических цен предметов Counter-Strike 2 (CS2) на базе FastAPI, PostgreSQL (Neon) и Preset.io.

---

## О проекте и мотивация

Надёжные API с полной историей сделок на рынке CS2 либо платные, либо имеют жёсткие ограничения на количество запросов и глубину истории. Этот проект решает задачу полностью автономно: сервис собирает справочник предметов и историю продаж из публичного API маркета, аккуратно дозагружает только новые сделки в PostgreSQL (Neon) и отдаёт чистые данные в Preset.io для построения дашбордов и отслеживания динамики цен. Всё на бесплатных тарифах serverless-инфраструктуры.

---

## Cтек технологий
* **Язык и управление зависимостями:** Python 3.14+, `uv`
* **Web-фреймворк и валидация:** FastAPI, Pydantic v2, `pydantic-settings`
* **HTTP-клиент:** `httpx` (асинхронный клиент с ограничением конкурентности через `asyncio.Semaphore`)
* **База данных и миграции:** PostgreSQL (Neon), async SQLAlchemy 2.0 (`asyncpg`), Alembic
* **Автоматизация и аналитика:** GitHub Actions (cron), Preset.io (Apache Superset)
* **Тестирование и качество кода:** `pytest`, `pytest-asyncio`, `aiosqlite`, `respx`, `ruff`

---

## Основные возможности

* **Инкрементальная синхронизация и дедупликация по граничному timestamp:**  
  При обновлении истории цен сервис запрашивает последнюю сохранённую метку времени `sold_at` и использует `collections.Counter` по кортежу цен `(price_rub, price_usd, price_eur)` на граничной секунде. Это позволяет корректно обрабатывать несколько сделок, прошедших в одну и ту же секунду, без потери данных и без дубликатов.
* **Точность финансовых расчётов (`Numeric` / `Decimal`):**  
  Все цены хранятся и обрабатываются без погрешностей `float`: `price_rub` с точностью `Numeric(11, 2)`, `price_usd` и `price_eur` — `Numeric(10, 3)`, а временные метки — в `DateTime(timezone=True)` (`TIMESTAMPTZ`).
* **Готовность к BI-аналитике в Preset.io:**  
  Нормализованная схема (`items` и `price_history` с составным индексом `ix_price_history_item_sold_at`) подходит для построения SQL Views с фильтрацией выбросов (например, диапазоны цен `P10–P90` по перцентилям) и расчёта дневных объёмов продаж.
* **Защита API и экономия ресурсов Neon:**  
  Все управляющие и синхронизирующие эндпоинты защищены заголовком `X-API-Key` с проверкой через `secrets.compare_digest`. Публичный `/api/v1/health` не обращается к БД, позволяя Neon автоматически уходить в sleep-режим при простое.

---

## Пример дашборда (Preset.io)

Пример аналитического дашборда в Preset.io на базе данных из Neon (средняя цена, оборот рынка, продажи за 24 часа, динамика диапазона цен `P10`–`AVG`–`P90` и топ предметов по объёму продаж):

![Preset.io Dashboard](docs/images/dashboard.png)

---

## API эндпоинты

| Метод | Путь | Авторизация | Описание |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Не требуется | Healthcheck сервиса |
| `GET` | `/api/v1/items/search` | `X-API-Key` | Поиск предметов по `hash_name` (`q`, `limit`) |
| `PATCH` | `/api/v1/items/{item_id}` | `X-API-Key` | Включение/отключение отслеживания (`is_active`) |
| `POST` | `/api/v1/items/sync_catalog` | `X-API-Key` | Синхронизация полного каталога предметов |
| `POST` | `/api/v1/price_history/sync_active` | `X-API-Key` | Инкрементальная синхронизация истории активных предметов |

---

## Быстрый старт и деплой

### 1. Локальный запуск (`uv`)

```bash
# Клонирование репозитория
git clone https://github.com/STICKf/CS2-Market-Parser.git
cd CS2-Market-Parser

# Установка зависимостей
uv sync
```

Создайте файл `.env` на основе `.env.example` и заполните переменные окружения (значения ниже — примеры):

| Переменная | Описание | Пример значения |
| :--- | :--- | :--- |
| `API_BASE_URL` | Базовый URL внешнего API маркета | `https://market.csgo.com/api/v2` |
| `API_SECRET_KEY` | Секретный ключ для заголовка `X-API-Key` | `your-secret-key` |
| `DATABASE_URL` | Строка подключения для `asyncpg` | `postgresql+asyncpg://user:pass@ep-example.neon.tech/neondb?ssl=require` |
| `COLLECTOR_CONCURRENCY` | Макс. число одновременных HTTP-запросов | `5` |

Примените миграции и запустите сервер:

```bash
# Применение миграций Alembic
uv run alembic upgrade head

# Запуск сервера разработки FastAPI
uv run fastapi dev src/cs2_market_parser/main.py
```

Запуск тестов (unit и интеграционных на `aiosqlite`, без обращения к боевой БД):

```bash
uv run pytest --ignore=tests/test_db_connection.py
```

### 2. Продакшн-деплой

* **FastAPI Cloud:**  
  Укажите entrypoint `src/cs2_market_parser/main.py` (объект `app`) и задайте те же 4 переменные окружения (`API_BASE_URL`, `API_SECRET_KEY`, `DATABASE_URL`, `COLLECTOR_CONCURRENCY`) в настройках окружения сервиса.
* **Neon PostgreSQL:**  
  Используйте драйвер `postgresql+asyncpg://...` с параметром `ssl=require` (без `sslmode=require`, так как `asyncpg` его не поддерживает).
* **GitHub Actions (Cron):**  
  В репозитории настроены два workflow:
  * `.github/workflows/sync_catalog.yml` — еженедельное обновление каталога (`0 1 * * 0` UTC).
  * `.github/workflows/sync_history.yml` — ежедневный сбор истории цен активных предметов (`0 0 * * *` UTC).  
  Для их работы добавьте в **Settings → Secrets and variables → Actions** два секрета: `API_BASE_URL` (URL вашего деплоя на FastAPI Cloud) и `API_KEY` (значение `API_SECRET_KEY`).
* **Preset.io:**  
  Подключайте Preset.io к базе Neon через отдельную read-only роль (например, `preset_reader` с правами только `SELECT` на таблицы `items`, `price_history` и аналитические SQL Views), не используя роль владельца БД.
