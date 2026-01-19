# Спецификация приложения: RuStore APK Uploader

## Обзор

Приложение для автоматизации загрузки Android APK файлов в RuStore Console. Это локальное web-приложение с UI для загрузки, управления версиями и отслеживания истории публикаций.

**Основная цель**: Заменить ручную загрузку через веб-консоль RuStore на автоматизированный процесс с валидацией, генерацией changelog через LLM и историей загрузок.

## User Persona

- **Опыт**: Публиковал приложения в RuStore вручную через веб-консоль
- **Частота**: Раз в неделю или две
- **Потребность**: Автоматизация рутины с сохранением контроля над процессом
- **Технический уровень**: Знает RuStore API, имеет API ключи, знаком с git

## Функциональные требования

### 1. Загрузка APK

#### 1.1 Выбор файла
- **Метод**: File picker (диалог выбора файла)
- **Количество**: По одному APK за раз
- **Поддерживаемые форматы**: `.apk` файлы

#### 1.2 Валидация APK (до загрузки)

**Базовая валидация**:
- Проверка что файл является валидным APK форматом
- Проверка размера файла (в пределах лимитов RuStore)

**Чтение метаданных из APK**:
- Автоматическое извлечение `versionName` и `versionCode` из `AndroidManifest.xml`
- Предзаполнение полей формы данными из APK

**Проверка подписи**:
- Валидация APK подписи
- Проверка соответствия подписи предыдущим версиям (в истории)

**Проверка версии**:
- Сравнение `versionCode` с предыдущими загрузками из истории
- Предупреждение если `versionCode` не уникален или меньше предыдущего
- При конфликте: auto-increment `versionCode` (опционально)

**Блокировка при ошибках**:
- Критические ошибки (невалидный APK, отсутствует подпись) блокируют загрузку
- Предупреждения (низкий versionCode) позволяют продолжить с явным подтверждением
- Подробные сообщения с инструкциями как исправить ошибку

### 2. Метаданные загрузки

#### 2.1 Version Information
- **versionName**: SemVer формат (major.minor.patch, например 1.0.0, 2.5.1-beta)
  - Автозаполнение из APK
  - Ручное редактирование разрешено
  - Валидация SemVer формата
- **versionCode**: Целое число
  - Автозаполнение из APK
  - Ручное редактирование разрешено
  - Auto-increment при конфликте с предыдущими версиями
  - Проверка уникальности относительно истории

#### 2.2 Track / Канал дистрибуции
- **Доступные опции**:
  - Alpha
  - Beta
  - Production
- **Выбор**: Ручной выбор через dropdown/radio buttons
- **Default**: Production (настраивается в settings)
- **RuStore**: Использует стандартную систему tracks

#### 2.3 Changelog (что нового в версии)
- **Формат**: Текстовое поле (multiline text input)
- **Генерация через LLM**:
  - Manual trigger: кнопка "Generate with AI"
  - Auto-detect git repository проекта
  - Анализ `git diff` для изменений
  - Генерация structured changelog
  - OpenAI-compatible API (формат OpenAI)
  - Редактируемый output после генерации
- **Требования**: Необязательное поле (можно пропустить)
- **Редактирование**: Ручное редактирование после генерации

#### 2.4 Дополнительные метаданные
- Комментарии/заметки к загрузке (опционально)
- Дата и время загрузки (автоматически)

### 3. Процесс загрузки

#### 3.1 Summary экран
Перед отправкой в RuStore:
- Показать summary экран со всей информацией:
  - APK файл (имя, размер)
  - versionName и versionCode
  - Выбранный track
  - Changelog (сгенерированный или ручной)
  - История изменений по сравнению с предыдущей версией
- **Confirmation dialog**: "Upload to RuStore?" с кнопками Confirm/Cancel
- Возможность вернуться назад и редактировать данные

#### 3.2 Выполнение загрузки
- **Статусные сообщения** в реальном времени:
  - "Validating APK..."
  - "Extracting metadata..."
  - "Generating changelog..." (если используется LLM)
  - "Uploading to RuStore..."
  - "Processing response..."
- **Кнопка отмены**: Возможность прервать загрузку на любом этапе
- **Прогресс**: Indeterminate или percentage прогресс-бар (если API поддерживает)

#### 3.3 Обработка ошибок API
При ошибке RuStore API:
- **Детальное сообщение об ошибке**: Текст ошибки + что делать
- **Retry button**: Повторить попытку с теми же данными
- **Сохранить draft**: Данные формы сохраняются для повторной попытки
- **Логирование**: Запись ошибки в лог-файл с деталями (timestamp, request, response)

#### 3.4 После успешной загрузки
- **Success notification**: Уведомление об успешной загрузке
- **RuStore Console URL**: Показать ссылку на загруженный APK в RuStore Console
- **Save to history**: Запись в историю загрузок
- **Очистить форму**: Сброс полей для следующей загрузки
- **Опционально**: Предложить "Upload another APK"

### 4. История загрузок

#### 4.1 Хранение данных
- **Формат**: JSON файл на диске (например, `uploads_history.json`)
- **Локация**: Рабочая директория приложения
- **Структура записи**:
  ```json
  {
    "id": "uuid",
    "timestamp": "2025-01-18T10:30:00Z",
    "apk_file": {
      "name": "app-release-1.0.0.apk",
      "path": "/path/to/apk",
      "size_bytes": 12345678
    },
    "version": {
      "name": "1.0.0",
      "code": 1
    },
    "track": "Production",
    "changelog": "- Added new feature\n- Fixed bug",
    "status": "success",
    "rustore_url": "https://console.rustore.ru/...",
    "api_response": {
      "upload_id": "...",
      "status": "uploaded"
    },
    "error": null
  }
  ```

#### 4.2 UI истории
- **Таблица с историей**:
  - Колонки: Дата, Version, Track, APK file, Status, Actions
  - Сортировка по дате (сначала новые)
  - Кликабельные строки для просмотра деталей
- **Детали загрузки**:
  - Полная информация о загрузке
  - Использованные метаданные
  - Response от RuStore API
  - Ошибка (если была)
  - RuStore Console URL
- **Фильтры и поиск**:
  - Фильтрация по статусу (success/error)
  - Фильтрация по track
  - Поиск по version name/code
  - Диапазон дат

### 5. LLM Интеграция (Changelog Generation)

#### 5.1 Конфигурация LLM
- **Провайдер**: OpenAI-compatible API
- **Хранение**: `.env` файл
  ```
  OPENAI_API_KEY=sk-...
  OPENAI_BASE_URL=https://api.openai.com/v1
  OPENAI_MODEL=gpt-4
  ```
- **Settings UI**: Отображение текущей конфигурации (только read-only, редактирование через .env)

#### 5.2 Git Diff Analysis
- **Auto-detect git repo**:
  - Определить git repository из пути APK файла
  - Если APK в subdirectory проекта, найти root repo
- **Git diff**:
  - Выполнить `git diff` для изменений с предыдущего тега/коммита
  - Передать diff в LLM для анализа
- **Fallback**: Если git не найден, использовать только APK metadata

#### 5.3 Генерация Changelog
- **Manual trigger**: Кнопка "Generate with AI"
- **Process**:
  1. Показать индикатор загрузки "Generating changelog..."
  2. Вызвать LLM API с git diff + metadata
  3. Заполнить текстовое поле сгенерированным changelog
  4. Разрешить ручное редактирование
- **Prompt**: Структурированный prompt для LLM (описать задачи, формат вывода)
- **Editable output**: Пользователь может изменить сгенерированный текст
- **Regenerate**: Кнопка для повторной генерации

## Нефункциональные требования

### Технический стек

#### Backend
- **Язык**: Python 3.8+
- **Framework**: FastAPI (recommended) или Flask
- **Зависимости**: Минимальный набор
  - `fastapi` / `flask`
  - `aiohttp` / `requests` (HTTP клиент для RuStore API)
  - `python-dotenv` (для .env файлов)
  - `pydantic` (валидация данных)
  - `apkutils` или `androguard` (парсинг APK)
  - `openai` (LLM API клиент)

#### Frontend
- **Framework**: React (recommended) или Vue.js
- **Build**: Vite или Create React App
- **UI Components**: Material-UI (MUI) или Chakra UI
- **State Management**: React Context или Zustand

#### Архитектура
- **Backend API**: REST API для взаимодействия frontend с backend
- **Static files**: Frontend статика обслуживается через backend
- **Single executable**: Опционально PyInstaller для создания `.exe`

### Безопасность

#### Хранение ключей
- **RuStore API credentials**:
  - Хранение в `.env` файле (не в коде)
  - Пример:
    ```
    RUSTORE_API_KEY=your_api_key
    RUSTORE_COMPANY_ID=company_123
    RUSTORE_APP_ID=app_456
    ```
- **LLM API credentials**:
  - Хранение в `.env` файле
  - Пример:
    ```
    OPENAI_API_KEY=sk-...
    OPENAI_BASE_URL=https://...
    OPENAI_MODEL=gpt-4
    ```
- **Settings UI**:
  - Отображение текущих настроек (маскированные ключи)
  - Редактирование настроек через UI (перезапись в .env)
  - Валидация формата ключей

#### Доступ к приложению
- **Local web UI**: Запускается на localhost
- **Порт**: Настраиваемый (default: 8000)
- **Аутентификация**: Не требуется (только для одного пользователя)
- **Network binding**: localhost only (127.0.0.1) для безопасности

### Производительность

- **Валидация APK**: < 5 секунд для APK до 100MB
- **Генерация changelog**: < 30 секунд (зависит от LLM API)
- **Загрузка в RuStore**: Зависит от размера APK и сети, прогресс-индикатор
- **UI responsiveness**: < 100ms на действия пользователя

### Логирование

**Комбинированное логирование**:
1. **Файловое логирование**:
   - Файл: `app.log` в рабочей директории
   - Уровни: DEBUG, INFO, WARNING, ERROR
   - Ротация логов (например, 10MB max, 3 files)
   - Содержание:
     - Запуск/остановка приложения
     - Каждая операция загрузки (APK validate, upload, etc)
     - API запросы к RuStore (request/response)
     - Ошибки с stacktrace
     - LLM API вызовы

2. **Console logging**:
   - Вывод в stdout при запуске через терминал
   - Полезно для отладки при разработке

3. **UI notifications**:
   - Toast/snackbar сообщения в UI
   - Индикация прогресса операций
   - Error alerts с деталями

### Кроссплатформенность
- **Windows**: Основная платформа (приоритет)
- **Linux**: Поддержка (Ubuntu/Debian)
- **macOS**: Поддержка (если возможно)
- **Python**: 3.8+ (максимальная совместимость)

## UI/UX Спецификация

### Структура приложения

#### Главное окно (Layout)
- **Header**:
  - Логотип/название приложения: "RuStore APK Uploader"
  - Settings button
  - Help button

- **Main Content Area**:
  - **Tab 1**: Upload Form (по умолчанию)
  - **Tab 2**: Upload History

#### Tab 1: Upload Form

**Раздел 1: Выбор APK**
- File picker button: "Select APK File"
- После выбора:
  - Имя файла
  - Размер файла
  - Иконка APK (если возможно извлечь)
  - Кнопка "Change file"

**Раздел 2: Metadata**
- **Version Name**: Text input с автозаполнением из APK
  - Placeholder: "1.0.0"
  - Валидация SemVer
- **Version Code**: Number input с автозаполнением из APK
  - Placeholder: "1"
  - Кнопка "Auto-increment" при конфликте
- **Track**: Dropdown (Alpha, Beta, Production)
  - Default: Production

**Раздел 3: Changelog**
- Textarea для ввода changelog
- Кнопка "Generate with AI" (если настроен LLM)
  - При нажатии: показать loading spinner
  - После генерации: заполнить textarea
- Placeholder: "Опишите изменения в этой версии..."
- Optional field (можно пропустить)

**Раздел 4: Actions**
- Primary button: "Review & Upload" (disabled если не выбран APK или ошибки валидации)
- Secondary button: "Clear Form"

**Summary Modal/Dialog**:
При нажатии "Review & Upload":
- Заголовок: "Ready to Upload"
- Содержание:
  - APK: app-release-1.0.0.apk (15.2 MB)
  - Version: 1.0.0 (code: 1)
  - Track: Production
  - Changelog: [preview first 3 lines]
  - ⚠️ Предупреждения (если есть)
- Кнопки:
  - "Cancel" (вернуться к форме)
  - "Upload to RuStore" (primary)

**Progress Overlay**:
Во время загрузки:
- Заголовок: "Uploading to RuStore..."
- Статусные сообщения (list):
  - ✓ Validating APK...
  - ✓ Extracting metadata...
  - → Uploading to RuStore... (in progress)
- Progress bar (indeterminate)
- Кнопка "Cancel" (внизу)

**Success Dialog**:
- Заголовок: "✓ Upload Successful!"
- Содержание:
  - Version: 1.0.0 uploaded to Production track
  - RuStore Console: [link to console]
- Кнопка: "OK" (закрывает и очищает форму)

**Error Dialog**:
- Заголовок: "✕ Upload Failed"
- Содержание:
  - Error message: [detalized error]
  - What to do: [instructions]
- Кнопки:
  - "Retry" (повторить попытку)
  - "Close" (вернуться к форме)

#### Tab 2: Upload History

**Фильтры** (вверху):
- Search input (поиск по version/APK name)
- Filter by Status: All, Success, Error
- Filter by Track: All, Alpha, Beta, Production
- Date range picker (optional)

**Таблица истории**:
| Date | Version | Track | APK File | Status | Actions |
|------|---------|-------|----------|--------|---------|
| 2025-01-18 | 1.0.0 | Production | app-release.apk | ✓ Success | [View] |
| 2025-01-15 | 0.9.5 | Beta | app-beta.apk | ✕ Error | [View] |

**Детали загрузки** (при клике на "View"):
- Modal dialog с полной информацией:
  - Все метаданные
  - Changelog
  - RuStore response
  - Error details (если были)
  - Кнопка "Close"

### Settings UI

**Доступ**: Кнопка "Settings" в header

**Разделы**:

**RuStore Configuration**:
- API Key: masked input (`sk-********`)
- Company ID: text input
- App ID: text input
- Default Track: dropdown
- Кнопка "Test Connection" (проверить валидность ключей)
- Кнопка "Save" (перезаписать в .env)

**LLM Configuration**:
- API Provider: text input (base URL)
- API Key: masked input
- Model: text input (например, "gpt-4")
- Кнопка "Test Connection" (проверить API)
- Кнопка "Save" (перезаписать в .env)

**Application Settings**:
- Server Port: number input (default: 8000)
- Log Level: dropdown (DEBUG, INFO, WARNING, ERROR)
- Кнопка "Save & Restart" (перезапустить сервер)

### Help UI

**Доступ**: Кнопка "Help" в header

**Содержание**:
- **Getting Started**: Краткая инструкция как начать
- **How to Upload**: Пошаговый гайд
- **Troubleshooting**: Частые проблемы и решения
- **API Documentation**: Ссылка на RuStore Console API docs
- **About**: Версия приложения, лицензия

## RuStore API Интеграция

### API Эндпоинты

**Примечание**: Точные эндпоинты зависят от документации RuStore Console API. Ниже примерная структура.

#### 1. Загрузка APK
```
POST /api/v1/applications/{appId}/uploads
```

**Request**:
- Multipart/form-data:
  - `file`: APK binary
  - `track`: alpha/beta/production
  - `versionName`: string
  - `versionCode`: integer
  - `changelog`: string (optional)

**Response**:
```json
{
  "uploadId": "upload_123",
  "status": "uploaded",
  "consoleUrl": "https://console.rustore.ru/..."
}
```

#### 2. Статус загрузки
```
GET /api/v1/uploads/{uploadId}
```

**Response**:
```json
{
  "status": "processing",
  "progress": 75
}
```

#### 3. Получение информации о приложении
```
GET /api/v1/applications/{appId}
```

**Response**:
```json
{
  "appId": "app_456",
  "name": "My App",
  "latestVersion": {
    "name": "0.9.5",
    "code": 5
  }
}
```

### Обработка ошибок API

| HTTP Code | Описание | Действие |
|-----------|----------|----------|
| 200 | Success | Показать success notification |
| 400 | Bad Request | Показать error с деталями |
| 401 | Unauthorized | Проверить API ключ в settings |
| 403 | Forbidden | Недостаточно прав |
| 409 | Conflict (duplicate version) | Предложить auto-increment versionCode |
| 413 | Payload Too Large | APK превышает лимит размера |
| 422 | Unprocessable Entity | Ошибка валидации метаданных |
| 429 | Too Many Requests | Retry с exponential backoff |
| 500 | Server Error | Retry later, показать error |

## Installation & Setup

### Требования
- Python 3.8 или выше
- pip (Python package manager)
- 100MB свободного дискового пространства

### Установка

#### Вариант 1: Из исходников
```bash
git clone https://github.com/your-repo/rustore-apk-uploader.git
cd rustore-apk-uploader
pip install -r requirements.txt
```

#### Вариант 2: Standalone executable (Windows)
- Скачать `rustore-uploader.exe`
- Запустить дважды кликнув

### Конфигурация

#### Создать `.env` файл:
```env
# RuStore API Credentials
RUSTORE_API_KEY=your_rustore_api_key_here
RUSTORE_COMPANY_ID=your_company_id
RUSTORE_APP_ID=your_app_id

# LLM API Credentials (optional)
OPENAI_API_KEY=sk-your_openai_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# Application Settings
APP_PORT=8000
LOG_LEVEL=INFO
```

### Запуск

#### Через Python:
```bash
python main.py
```

#### Через executable:
```bash
rustore-uploader.exe
```

**Ожидаемый вывод**:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

**Доступ**: Открыть браузер на `http://localhost:8000`

## Development Plan

### Phase 1: Core MVP (2-3 недели)
- Backend API (FastAPI)
- APK parsing и validation
- RuStore API интеграция (upload)
- Basic frontend (React)
- Форма загрузки с metadata
- История загрузок (JSON файл)
- Базовое логирование

### Phase 2: LLM Integration (1 неделя)
- Git diff analysis
- OpenAI API интеграция
- UI для генерации changelog
- Редактирование сгенерированного текста

### Phase 3: Polish & UX (1 неделя)
- Settings UI
- Summary screen
- Progress indicators
- Error handling improvements
- Help documentation
- README

### Phase 4: Testing & Release (1 неделя)
- Unit тесты
- Integration тесты с test app в RuStore
- Bug fixes
- Documentation
- PyInstaller packaging (optional)

## Риски и Mitigation

### Технические риски

| Риск | Вероятность | Влияние | Mitigation |
|------|-------------|---------|------------|
| RuStore API изменится | Средняя | Высокое | Version API endpoints, fallback на ручную загрузку |
| APK parsing сломается | Низкая | Среднее | Использовать проверенные библиотеки (androguard), fallback на ручной ввод версий |
| LLM API downtime | Средняя | Низкое | Кэширование git diff, возможность ручного ввода changelog |
| Git repository не найден | Средняя | Низкое | Fallback на ручной ввод, warning в UI |

### User Experience риски

| Риск | Mitigation |
|------|------------|
| Пользователь не знает API ключи | Подробная инструкция в README + Help UI |
| Сложно понять ошибки | Детальные сообщения с "что делать" |
| Потеря данных при сбое | Сохранение draft, логирование, история загрузок |
| Медленная загрузка больших APK | Progress bar, возможность отмены |

## Будущие улучшения (Post-MVP)

- Batch загрузка (несколько APK одновременно)
- Автоматический мониторинг папки (folder watch)
- Интеграция с CI/CD (CLI режим)
- Поддержка других app stores (Google Play, Huawei AppGallery)
- Расширенная аналитика и отчеты
- Dark mode в UI
- Мобильная версия UI

## Документация

### Required Documentation

1. **README.md**:
   - Overview и screenshots
   - Installation instructions
   - Quick start guide
   - Configuration (.env файл)
   - Troubleshooting

2. **Help UI** (встроенная в приложение):
   - Getting Started
   - How to Upload APK
   - Troubleshooting
   - FAQ

3. **Code Comments**:
   - Docstrings для функций
   - Комментарии для сложной логики

4. **API Documentation** (для разработчиков):
   - Backend API endpoints
   - RuStore API integration details
   - LLM integration details

## Success Criteria

Приложение считается успешным если:
- ✅ Пользователь может загрузить APK в RuStore < 2 минут
- ✅ Валидация APK предотвращает ошибки загрузки
- ✅ История загрузок позволяет отследить все версии
- ✅ LLM генерирует качественный changelog (экономия времени)
- ✅ Ошибки обрабатываются с понятными сообщениями
- ✅ Установка и настройка занимает < 10 минут
- ✅ Приложение работает на Windows без дополнительных зависимостей

---

**Версия спецификации**: 1.0
**Дата**: 2025-01-18
**Статус**: Draft (готов к реализации)
