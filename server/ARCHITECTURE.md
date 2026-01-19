# Архитектура RuStore API Клиента

Подробное описание архитектуры интеграции с RuStore API.

## Обзор

RuStore API клиент реализует официальную спецификацию RuStore с использованием JWE токенов для авторизации. Архитектура построена по принципу разделения ответственности с модулями авторизации, клиента и бизнес-логики.

## Структура модулей

```
services/
├── rustore_auth.py        # Авторизация (JWE токен)
├── rustore_client_v3.py   # API клиент
├── apk_service.py         # Валидация APK
├── llm_service.py         # Генерация changelog
└── history_service.py     # Управление историей
```

## 1. Модуль авторизации (`rustore_auth.py`)

### Назначение
Генерация JWE токена для аутентификации запросов к RuStore API.

### Класс `RuStoreAuth`

```python
class RuStoreAuth:
    def __init__(self):
        self.private_key = self._load_private_key()
        self.key_id = config.RUSTORE_KEY_ID
        self._jwe_token = None      # Кешированный токен
        self._token_expiry = None    # Время истечения
```

### Алгоритм генерации подписи

```
┌─────────────────────────────────────────────┐
│ 1. Конкатенация: keyId + timestamp         │
│    "123456" + "2024-06-18T11:49:08..."     │
│    = "1234562024-06-18T11:49:08..."         │
└─────────────────┬───────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────┐
│ 2. SHA512 хеш от сообщения                  │
│    hash = SHA512(message)                   │
└─────────────────┬───────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────┐
│ 3. RSA подпись хеша (SHA512withRSA)         │
│    signature = RSA_sign(hash, private_key)  │
└─────────────────┬───────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────┐
│ 4. Base64 кодирование                       │
│    signature_b64 = Base64(signature)        │
└─────────────────────────────────────────────┘
```

### Методы

#### `get_auth_payload()` - Генерация тела запроса авторизации

```python
def get_auth_payload(self) -> dict:
    """
    Генерирует payload для POST /public/auth
    Returns:
        {
            "keyId": "123456",
            "timestamp": "2024-06-18T11:49:08.290+03:00",
            "signature": "U4kh.......nFkbuw=="
        }
    """
```

#### `get_jwe_token(http_client)` - Получение JWE токена

```python
async def get_jwe_token(self, http_client) -> str:
    """
    Запрашивает JWE токен у RuStore API.
    Кеширует токен на 14 минут (ttl=900s).

    Returns:
        JWE токен для использования в заголовке Authorization
    """
```

### Кеширование токена

- Токен кешируется в памяти (`self._jwe_token`)
- TTL токена: 900 секунд (15 минут)
- Автоматическое обновление за 60 секунд до истечения
- При перезапуске сервера кеш сбрасывается

## 2. API Клиент (`rustore_client_v3.py`)

### Назначение
Выполнение запросов к RuStore API с автоматической авторизацией.

### Класс `RuStoreClient`

```python
class RuStoreClient:
    def __init__(self):
        self.base_url = config.RUSTORE_BASE_URL
        self.app_id = config.RUSTORE_APP_ID  # Package name
        self.auth = rustore_auth
```

### Метод `_make_request()`

Центральный метод для выполнения всех API запросов:

```python
async def _make_request(
    self,
    method: str,      # GET, POST, etc.
    endpoint: str,    # API endpoint (без base URL)
    data: dict,       # Тело запроса (JSON)
    files: dict,      # Файлы для загрузки
    params: dict      # Query параметры
) -> dict:
    """
    Выполняет запрос к RuStore API с авторизацией.
    Автоматически получает и использует JWE токен.
    """
```

#### Процесс выполнения запроса

```
┌──────────────────────┐
│ 1. Создаётся сессия  │
│    aiohttp.Client    │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ 2. Получается JWE    │
│    token             │
│    (с кешем)         │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ 3. Формируется       │
│    запрос:           │
│    Authorization:    │
│    Bearer {jwe}      │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ 4. Отправляется      │
│    запрос к API      │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ 5. Обрабатывается    │
│    ответ             │
└──────────────────────┘
```

### Метод `test_connection()`

Проверка подключения к RuStore API:

```python
async def test_connection(self) -> dict:
    """
    Проверяет соединение с RuStore API.
    Запрашивает список приложений.
    """
    result = await self._make_request("GET", "/v1/application")
    if success:
        return {
            "success": True,
            "message": "Connection successful",
            "details": {"apps_count": len(apps)}
        }
```

### Метод `upload_apk()`

Загрузка APK в RuStore (многошаговый процесс):

```python
async def upload_apk(
    self,
    apk_path: str,
    version_name: str,
    version_code: int,
    track: str,
    changelog: str
) -> dict:
    """
    Многошаговая загрузка APK:
    1. Создание черновика версии
    2. Загрузка APK файла
    3. Подготовка к публикации
    """
```

#### Детали процесса загрузки

```
┌─────────────────────────────────────────┐
│ Шаг 1: Создать черновик                 │
│ POST /v1/application/{package}/version │
│ Body: {                                 │
│   "versionName": "1.0.0",               │
│   "versionCode": "1"                    │
│ }                                       │
│ Response: { "id": "version_123" }       │
└────────────┬────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│ Шаг 2: Загрузить APK                    │
│ POST /v1/application/{pkg}/ver/{id}/... │
│ Content-Type: multipart/form-data       │
│ Response: 200 OK                        │
└────────────┬────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────┐
│ Шаг 3: Готово к публикации              │
│ Версия создана и готова к модерации    │
│ (опционально: загрузка изображений)     │
└─────────────────────────────────────────┘
```

### Метод `get_upload_status()`

Проверка статуса версии:

```python
async def get_upload_status(self, upload_id: str) -> dict:
    """
    Получает статус версии из RuStore API.
    Possible statuses: DRAFT, MODERATION, PUBLISHED, etc.
    """
```

## 3. Модуль валидации APK (`apk_service.py`)

### Используемые библиотеки
- **Androguard** - парсинг APK файлов
- **zipfile** - проверка формата
- **hashlib** - вычисление fingerprint сертификата

### Класс `APKService`

```python
class APKService:
    MAX_APK_SIZE = 500 * 1024 * 1024  # 500MB
```

### Метод `validate_apk()`

```python
async def validate_apk(self, file_path: str) -> ApkValidationResponse:
    """
    Проверяет APK файл и извлекает метаданные.

    Проверки:
    1. Существует ли файл
    2. Размер файла (< 500MB)
    3. Валидный ZIP формат
    4. Наличие подписи APK
    5. Извлечение метаданных

    Returns:
        ApkValidationResponse {
            valid: bool,
            metadata: {
                versionName: str,
                versionCode: int,
                packageName: str,
                signature: { valid: bool, fingerprint: str }
            },
            warnings: list,
            errors: list
        }
    """
```

## 4. Модуль истории (`history_service.py`)

### Хранение данных
- **Формат**: JSON
- **Локация**: `uploads_history.json`
- **Структура**: массив записей о загрузках

### Запись загрузки

```python
{
  "id": "uuid",
  "timestamp": "2025-01-18T10:30:00Z",
  "apkFile": {
    "name": "app-release-1.0.0.apk",
    "sizeBytes": 12345678
  },
  "version": {
    "name": "1.0.0",
    "code": 1
  },
  "track": "production",
  "changelog": "...",
  "status": "success",  # или "error"
  "rustoreUrl": "https://...",
  "gitInfo": {
    "commit": "abc123",
    "branch": "main"
  }
}
```

## 5. Модуль LLM (`llm_service.py`)

### Генерация changelog

```python
async def generate_changelog(
    apk_path: str,
    version_name: str,
    previous_version: str
) -> GenerateChangelogResponse:
    """
    Генерирует changelog через LLM на основе git diff.

    Процесс:
    1. Найти git репозиторий
    2. Выполнить git diff с предыдущей версии
    3. Отправить diff + metadata в LLM
    4. Вернуть структурированный changelog
    """
```

### Промпт для LLM

```
Generate a changelog for version {version_name}.

Previous version: {previous_version}

Git changes:
{git_diff}

Please generate in this format:

### New Features
- Feature 1
- Feature 2

### Bug Fixes
- Bug 1
- Bug 2

### Improvements
- Improvement 1
```

## Поток данных при загрузке

```
┌──────────────┐
│ Frontend     │
│ (React)      │
└──────┬───────┘
       │
       │ POST /api/upload
       │
       ▼
┌───────────────────────────────────────┐
│ API Layer (FastAPI)                  │
│ - Валидация запроса                  │
│ - Вызов rustore_client.upload_apk()  │
└───────┬───────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────┐
│ RuStoreClient                         │
│ 1. Создать черновик версии             │
│ 2. Загрузить APK                      │
│ 3. Вернуть результат                  │
└───────┬───────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────┐
│ HistoryService                        │
│ - Сохранить в JSON                    │
│ - Записать в лог                     │
└───────────────────────────────────────┘
```

## Обработка ошибок

### Стратегия обработки ошибок

1. **API ошибки** - логируются с деталями, возвращаются пользователю
2. **Временные ошибки** - можно попробовать retry
3. **Критические ошибки** - блокируют операцию, возвращают детальное сообщение

### Формат ошибки

```python
{
    "success": False,
    "error": {
        "code": "ERROR_CODE",
        "message": "Человекочитаемое сообщение",
        "details": "Детали ошибки",
        "suggestion": "Что сделать"  # опционально
    }
}
```

## Безопасность

### Защита приватного ключа

```python
def _load_private_key(self):
    """
    Приватный ключ загружается из .env файла.
    Никогда не логируется и не включается в ответы API.
    """
```

### Маскирование в UI

```python
def _mask_api_key(key: str) -> str:
    """
    Маскирует API ключ для отображения в UI.
    sk-************ (первые 7 + последние 4 символа)
    """
```

### Привязки к localhost

```python
# Server binds to 127.0.0.1 only
uvicorn.run("main:app", host="127.0.0.1", port=8000)
```

## Производительность

### Асинхронные операции

Все I/O операции асинхронные:
- `async def` для всех методов API
- `aiohttp` для HTTP запросов
- Не блокирует event loop

### Кеширование

- JWE токен кешируется на 14 минут
-避免了 частых запросов авторизации
- Значительно ускоряет запросы

## Логирование

### Уровни логирования

```python
logger.debug()  # Детальная отладка
logger.info()   # Информационные сообщения
logger.warning() # Предупреждения
logger.error()  # Ошибки
```

### Структурированные логи

```json
{
  "timestamp": "2025-01-18T10:30:00Z",
  "level": "INFO",
  "message": "APK uploaded successfully",
  "context": {
    "uploadId": "upload_123",
    "version": "1.0.0"
  }
}
```

## Тестирование

### Unit тесты (будущее)

```python
# tests/test_rustore_auth.py
def test_signature_generation():
    auth = RuStoreAuth()
    payload = auth.get_auth_payload()
    assert "signature" in payload
    assert "timestamp" in payload

# tests/test_apk_service.py
async def test_apk_validation():
    service = APKService()
    result = await service.validate_apk("test.apk")
    assert result.valid == True
```

### Интеграционные тесты (будущее)

```python
# tests/test_rustore_client.py
async def test_upload_flow():
    client = RuStoreClient()
    result = await client.upload_apk(...)
    assert result["success"] == True
```

## Дальнейшее развитие

### Планируемые улучшения

1. **Загрузка изображений**
   - Иконка приложения
   - Скриншоты (несколько)

2. **Автоматическая публикация**
   - После прохождения модерации
   - Определяемое пользователем время

3. **Retry механизм**
   - При временных ошибках сети
   - Exponential backoff

4. **Параллельная загрузка**
   - Нескольких APK одновременно
   - Batch операции

### Мониторинг

```python
# Метрики для мониторинга
{
  "uploads_total": 100,
  "uploads_success": 95,
  "uploads_failed": 5,
  "avg_upload_time": 45.2  # seconds
}
```

## Related Documentation

- [README.md](README.md) - Общая документация
- [RUSTORE_SETUP.md](RUSTORE_SETUP.md) - Инструкция по настройке
- [API_SPEC.md](../API_SPEC.md) - Спецификация API
- [RuStore API Docs](https://www.rustore.ru/help/work-with-rustore-api) - Официальная документация
