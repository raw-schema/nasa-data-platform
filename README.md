
**Версия 1.0**
Пока что для экзопланет нет сущностей и витрин, в этой версии пайплайн работает только с астероидами.
Так же недописаны тесты
Обязательно сначала получить ключ 
ETL-пайплайн для сбора, обработки и анализа открытых данных NASA. Данные загружаются из NASA NeoWs REST API (астероиды) и NASA Exoplanet Archive TAP API (экзопланеты), сохраняются в PostgreSQL, преобразуются с помощью **dbt** под управлением **Apache Airflow** и визуализируются в **Apache Superset**.


- **RAW** — хранение исходных данных API,вложенные поля в формате JSONB с метаданными загрузки (`batch_id`, `loaded_at`).
- **STAGING** — очистка данных, нормализация полей и приведение типов.
- **CORE** — основные сущности и факты хранилища данных.
- **MARTS** — аналитические витрины для построения отчётов и дашбордов.

Преобразование данных на уровнях STAGING, CORE и MARTS выполняется с помощью dbt.

## Быстрый старт

### 1. Клонирование репозитория

```bash
git clone https://github.com/raw-schema/nasa-data-platform.git
cd nasa-data-platform
```

### 2. Настройка переменных окружения

Создайте файл `.env` на основе шаблона:

```bash
cp .env.example .env
```

Откройте `.env` и заполните необходимые параметры:

- `NASA_API_KEY` — личный API-ключ NASA для доступа к NeoWs API.
- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` — параметры подключения к PostgreSQL.
- `AIRFLOW_FERNET_KEY`, `AIRFLOW_JWT_SECRET`, `SUPERSET_SECRET_KEY` — секретные ключи для соответствующих сервисов.

Для генерации секретных ключей в Linux/WSL2 можно использовать команду:

```bash
python3 -c "import secrets, base64; print('POSTGRES_PASSWORD=' + secrets.token_urlsafe(16)); print('AIRFLOW_FERNET_KEY=' + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()); print('AIRFLOW_JWT_SECRET=' + secrets.token_hex(32)); print('SUPERSET_SECRET_KEY=' + secrets.token_hex(32))"
```

**Получение NASA API Key:**

1. Перейдите на [https://api.nasa.gov/](https://api.nasa.gov/).
2. Заполните регистрационную форму.
3. Получите персональный API-ключ на электронную почту.

Для полноценной загрузки данных рекомендуется использовать собственный ключ NASA API.

### 3. Подготовка каталогов

Для Linux и WSL2 создайте необходимые каталоги и настройте права доступа для Airflow:

```bash
mkdir -p airflow/dags airflow/logs logs
sudo chown -R 50000:0 airflow/logs logs
sudo chmod -R g+rwX airflow/logs logs
```

### 4. Запуск контейнеров

Запустите все сервисы проекта:

```bash
docker compose up -d --build
```

Проверить состояние контейнеров можно командой:

```bash
docker compose ps
```

После запуска сервисы доступны по адресам:

- **Apache Airflow:** http://localhost:8080
- **Apache Superset:** http://localhost:8088

### 5. Инициализация базы данных

Для создания необходимых схем и таблиц RAW выполните скрипт инициализации внутри контейнера Airflow:

```bash
docker compose exec airflow-api-server python3 /app/scripts/init_db.py
```

### 6. Запуск ETL-пайплайна

Откройте Apache Airflow и запустите DAG `nasa_neows_pipeline`.

При ручном запуске укажите начальную и конечную даты в формате `YYYY-MM-DD`.

Пайплайн выполняет следующие этапы:

1. **`ingest_neows_feed`** — получение данных об астероидах и их сближениях с Землёй через NASA NeoWs Feed API.
2. **`ingest_neows_lookup`** — получение подробной информации об уникальных астероидах через NASA NeoWs Lookup API.
3. **`dbt_run_neo`** — преобразование данных и построение моделей dbt.
4. **`dbt_test_neo`** — выполнение проверок качества данных.

Для первоначального запуска рекомендуется использовать небольшой диапазон дат.

### 7. Настройка Apache Superset

После запуска контейнеров необходимо создать администратора Superset.

Выполните команды:

```bash
docker compose exec superset superset fab create-admin \
    --username admin \
    --firstname Admin \
    --lastname User \
    --email admin@example.com \
    --password <ваш_пароль>

docker compose exec superset superset db upgrade
docker compose exec superset superset init
```

Откройте http://localhost:8088 и войдите под созданной учётной записью.


### 8. Запуск локальных тестов

Для локального запуска Python-тестов создайте виртуальное окружение и установите зависимости:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Запуск тестов:

```bash
pytest -v
```

## Ограничения NASA API

NASA API устанавливает ограничения на количество запросов. Стандартный персональный API-ключ имеет лимит до 1000 запросов в час.

Особенности загрузки NeoWs:

- **Feed API** — получение данных за выбранный период с ограничением продолжительности одного запроса до 7 дней.
- **Lookup API** — отдельный запрос для получения подробной информации по каждому уникальному `asteroid_id`.

Поэтому продолжительность первоначальной загрузки зависит от выбранного временного диапазона, количества уникальных астероидов и доступной квоты API.

## Дальнейшее развитие проекта

- Расширение аналитических витрин и сценариев анализа данных.
- Улучшение инкрементальной загрузки и обработки повторных запросов.
- Развитие мониторинга ETL-процессов.
- Расширение набора модульных и интеграционных тестов.
