# RuStore API Настройка

Полная инструкция по настройке интеграции с RuStore API с использованием JWE токенов.

## Содержание

1. [Требования](#требования)
2. [Генерация ключевой пары](#генерация-ключевой-пары)
3. [Получение токена авторизации](#получение-токена-авторизации)
4. [Настройка .env файла](#настройка-env-файла)
5. [Проверка подключения](#проверка-подключения)
6. [Устранение проблем](#устранение-проблем)

## Требования

- ✅ Аккаунт разработчика RuStore
- ✅ Хотя бы **одно опубликованное приложение** в RuStore Console
- ✅ Роли **Владелец компании** или **Администратор**
- ✅ Python 3.8+ на компьютере

## Генерация ключевой пары

### Шаг 1: Откройте RuStore Console

Перейдите на [console.rustore.ru](https://console.rustore.ru/) и авторизуйтесь.

### Шаг 2: Перейдите в API RuStore

1. Нажмите на вкладку **Компания** (для юр. лиц) или **Разработчик** (для физ. лиц)
2. В левом боковом меню выберите **API RuStore**

### Шаг 3: Создайте ключ

1. Нажмите кнопку **Создать ключ**
2. Заполните параметры:
   - **Название ключа**: любое название (до 255 символов), например "APK Uploader"
   - **Приложения**: выберите приложения, к которым будет доступ
   - **Методы API**: выберите методы "Приложения" → "Загрузка и публикация приложений"
3. Нажмите **Сгенерировать ключ**

### Шаг 4: Сохраните приватный ключ

⚠️ **ВАЖНО**: Приватный ключ показывается **только один раз**!

1. В появившемся окне скопируйте **приватный ключ** полностью
2. Сохраните его в безопасном месте
3. Запомните или запишите **ID ключа** (виден в таблице ключей)

Приватный ключ будет выглядеть так:

```
-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA3C9h...очень длинная строка...bNnA
MIIEvwIBADANBgkqhkiG9w0BAQEFAASCBKkwggSlAgEAAoIBAQCqrz/bNigYhw6
txNeNI3xcXgs0xsJJQeXLjt0vpF2B8dJKcAUuzaf9fZnHLUchCuEaFugz8FFNv8i
...несколько строк ключа...
-----END RSA PRIVATE KEY-----
```

## Получение токена авторизации

RuStore API использует двухэтапную авторизацию:

### Этап 1: Генерация подписи

Алгоритм создания `signature`:

1. **Создать сообщение**: конкатенация `keyId` + `timestamp`
   ```
   Пример:
   keyId: "123456"
   timestamp: "2024-06-18T11:49:08.290+03:00"
   Сообщение: "1234562024-06-18T11:49:08.290+03:00"
   ```

2. **Вычислить SHA512 хеш** от сообщения

3. **Подписать хеш** приватным RSA ключом (алгоритм SHA512withRSA)

4. **Закодировать в Base64**

### Этап 2: Получение JWE токена

**Запрос**:
```http
POST https://public-api.rustore.ru/public/auth
Content-Type: application/json

{
  "keyId": "123456",
  "timestamp": "2024-06-18T11:49:08.290+03:00",
  "signature": "U4kh.......nFkbuw=="
}
```

**Ответ**:
```json
{
  "code": "OK",
  "body": {
    "jwe": "eyJlbmMiOiJBM......nuuM227D_O1A",
    "ttl": 900
  },
  "timestamp": "2024-06-18T11:49:08.290+03:00"
}
```

Полученный `jwe` токен используется в заголовке всех последующих запросов:
```
Authorization: Bearer {jwe}
```

**Важно**: Токен действует 15 минут (900 секунд). Приложение автоматически обновляет его.

## Настройка .env файла

Создайте `.env` файл в директории `server/`:

```bash
cd server
cp .env.example .env
```

Отредактируйте `.env` файл:

```env
# ====================================================
# RuStore API Credentials
# ====================================================

# Приватный ключ из RuStore Console
# Включая BEGIN/END маркеры, все строки ключа
RUSTORE_PRIVATE_KEY=-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA3C9h...вставьте полный ключ сюда...
...все строки ключа...
-----END RSA PRIVATE KEY-----

# ID ключа из таблицы ключей в RuStore Console (число или UUID)
RUSTORE_KEY_ID=123456

# Имя пакета приложения (НЕ числовой ID!)
# Найти: RuStore Console -> ваше приложение -> Package Name
# Пример: com.example.myapp
RUSTORE_APP_ID=com.example.appname

# Базовый URL RuStore API (обычно не меняется)
RUSTORE_BASE_URL=https://public-api.rustore.ru/public

# ====================================================
# LLM API Credentials (опционально)
# ====================================================
OPENAI_API_KEY=sk-your_openai_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# ====================================================
# Application Settings
# ====================================================
APP_PORT=8000
LOG_LEVEL=INFO
```

### Где найти параметры:

#### `RUSTORE_PRIVATE_KEY`
- RuStore Console → **API RuStore**
- Таблица ключей → три точки (⋮) → **Показать ключ** (или при создании)
- Скопировать **приватный ключ** полностью с BEGIN/END маркерами

#### `RUSTORE_KEY_ID`
- RuStore Console → **API RuStore**
- Столбец **ID** в таблице ключей (число или UUID)

#### `RUSTORE_APP_ID` (ВАЖНО!)
- Это **имя пакета**, а НЕ числовой ID приложения!
- RuStore Console → ваше приложение
- Найти поле **Package Name**
- Пример: `com.company.appname`

❌ **Неправильно**: `2063560783` (числовой ID)
✅ **Правильно**: `com.example.myapp` (имя пакета)

## Проверка подключения

### 1. Запустите сервер

```bash
cd server
python main.py
```

Ожидаемый вывод:
```
INFO:     Started server process
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     RuStore private key loaded successfully
```

### 2. Откройте API документацию

Перейдите в браузере на: http://localhost:8000/api/docs

### 3. Протестируйте подключение

В Swagger UI:
1. Найдите метод `POST /api/settings/test-connection`
2. Нажмите **Try it out**
3. В теле запроса выберите service: `"rustore"`
4. Нажмите **Execute**

**Успешный ответ**:
```json
{
  "success": true,
  "service": "rustore",
  "message": "Connection successful",
  "details": {
    "apps_count": 5,
    "note": "Authentication working correctly"
  }
}
```

**Ошибка аутентификации**:
```json
{
  "success": false,
  "message": "Authentication failed",
  "details": {...}
}
```

См. [Устранение проблем](#устранение-проблем)

## Устранение проблем

### Ошибка: "Private key not configured"

**Причина**: Не указан или неверно указан приватный ключ

**Решение**:
1. Проверьте, что `.env` файл находится в папке `server/`
2. Убедитесь, что `RUSTORE_PRIVATE_KEY` содержит полный ключ
3. Проверьте наличие маркеров `-----BEGIN/END RSA PRIVATE KEY-----`
4. Убедитесь, что все строки ключа вставлены полностью

### Ошибка: "KeyId not configured"

**Причина**: Не указан `RUSTORE_KEY_ID`

**Решение**:
1. Откройте RuStore Console → **API RuStore**
2. Найдите столбец **ID** в таблице ключей
3. Скопируйте ID в `.env`:
```env
RUSTORE_KEY_ID=123456
```

### Ошибка: "Range timestamp not valid"

**Причина**: Системное время отличается от серверного более чем на 60 секунд

**Решение**:
1. Синхронизируйте системное время
2. Windows: Настройки → Время и язык → Синхронизация
3. Linux: `sudo ntpdate pool.ntp.org`

### Ошибка: "Signature encode error"

**Причина**: Неверный формат приватного ключа или ошибка при генерации подписи

**Решение**:
1. Пересоздайте ключ в RuStore Console
2. Убедитесь, что копируете **приватный** ключ, а не публичный
3. Проверьте, что ключ скопирован без лишних пробелов

### Ошибка: "App not found"

**Причина**: Указан числовой ID вместо имени пакета

**Решение**:
```env
# Неправильно:
RUSTORE_APP_ID=2063560783

# Правильно:
RUSTORE_APP_ID=com.example.myapp
```

Найдите **Package Name** в RuStore Console → ваше приложение

### Ошибка: "Authorization failed"

**Причина**: Неверный `RUSTORE_KEY_ID` или ключ не имеет доступа к приложению

**Решение**:
1. Проверьте, что `RUSTORE_KEY_ID` правильный
2. Убедитесь, что ключ имеет доступ к нужному приложению
3. Откройте настройки ключа в RuStore Console → проверьте раздел "Приложения"

### ImportError: No module named 'cryptography'

**Причина**: Не установлены зависимости

**Решение**:
```bash
pip install -r requirements.txt
```

## Процесс загрузки APK

После успешной настройки авторизации процесс загрузки выглядит так:

### 1. Создание черновика версии

```
POST /v1/application/{package}/version
```

Тело запроса:
```json
{
  "versionName": "1.0.0",
  "versionCode": "1"
}
```

Ответ:
```json
{
  "body": {
    "id": "version_id_123",
    "versionName": "1.0.0",
    "versionCode": "1",
    "status": "DRAFT"
  }
}
```

### 2. Загрузка APK файла

```
POST /v1/application/{package}/version/{version_id}/uploadFile
```

Тип: `multipart/form-data`
Поле: `file` с APK бинарником

### 3. Загрузка изображений (опционально)

- Иконка: `POST /v1/application/{package}/version/{version_id}/icon`
- Скриншоты: `POST /v1/application/{package}/version/{version_id}/screenshots`

### 4. Отправка на модерацию

```
POST /v1/application/{package}/version/{version_id}/publish
```

Тело запроса:
```json
{
  "publishType": "manual"
}
```

### 5. Публикация

После прохождения модерации при `publishType: "manual"` нужно опубликовать вручную через консоль или API.

## Полезные ссылки

- [Документация RuStore API](https://www.rustore.ru/help/work-with-rustore-api) - официальная документация
- [Авторизация в API](https://www.rustore.ru/help/work-with-rustore-api/api-authorization-process) - процесс авторизации
- [Получение токена](https://www.rustore.ru/help/work-with-rustore-api/api-authorization-token) - токен авторизации
- [Загрузка приложений](https://www.rustore.ru/help/work-with-rustore-api/api-upload-publication-app) - процесс публикации

## Безопасность

⚠️ **ВАЖНО**:
- Никогда не коммитьте `.env` файл в git
- Не передавайте приватный ключ третьим лицам
- Храните `.env` в безопасном месте
- При компрометации ключа удалите его в RuStore Console и создайте новый

## Поддержка

Если проблема не решена:

1. Проверьте логи в `server/app.log`
2. Установите `LOG_LEVEL=DEBUG` в `.env` для детального логирования
3. Откройте ISSUE на GitHub с логами и описанием проблемы
