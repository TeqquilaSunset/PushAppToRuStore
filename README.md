# RuStore APK Uploader

Автоматизированная система загрузки Android APK файлов в RuStore Console с AI-генерацией списка изменений.

## Обзор

RuStore APK Uploader — это полнофункциональное веб-приложение для упрощения процесса публикации Android приложений в RuStore. Приложение включает:

- **Валидацию APK**: автоматическая проверка и извлечение метаданных
- **Загрузку в RuStore**: прямая интеграция с API RuStore Console
- **Управление версиями**: обнаружение конфликтов версий
- **AI-ченджлоги**: автоматическая генерация списков изменений на основе git diff
- **Историю загрузок**: отслеживание всех операций с фильтрацией и поиском
- **Настройки**: управление учетными данными RuStore и LLM API

## Архитектура

Проект состоит из двух независимых компонентов:

### [client/](./client/) — Frontend
- React 18 + TypeScript
- Material-UI (MUI)
- Vite (сборка)
- Интерфейс загрузки файлов с drag & drop
- Управление историей и настройками

### [server/](./server/) — Backend
- FastAPI (Python)
- Валидация APK через androguard
- Интеграция с RuStore API
- Интеграция с LLM API (OpenAI-совместимые)
- Локальное хранилище истории (JSON)

## Требования

### Frontend
- Node.js 16+
- npm или yarn

### Backend
- Python 3.9+
- pip

## Установка и запуск

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd PushAppToRuStore
```

### 2. Установка Backend

```bash
cd server
pip install -r requirements.txt
cp .env.example .env
# Отредактируйте .env с вашими учетными данными
python main.py
```

Сервер запустится на `http://localhost:8000`

API документация: `http://localhost:8000/api/docs`

### 3. Установка Frontend

```bash
cd client
npm install
npm run dev
```

Фронтенд запустится на `http://localhost:3000`

## Конфигурация

### Backend (.env)

```env
# RuStore API Credentials
RUSTORE_API_KEY=your_rustore_api_key_here
RUSTORE_COMPANY_ID=your_company_id
RUSTORE_APP_ID=your_app_id
RUSTORE_BASE_URL=https://console.rustore.ru/api

# LLM API Credentials (опционально)
OPENAI_API_KEY=sk-your_openai_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# Application Settings
APP_PORT=8000
LOG_LEVEL=INFO
```

### RuStore Учетные данные

Для работы приложения необходимо:
1. API ключ RuStore Console
2. ID компании
3. ID приложения

Эти данные можно получить в [RuStore Console](https://console.rustore.ru/).

## Использование

### Загрузка APK

1. Откройте приложение `http://localhost:3000`
2. Перейдите на вкладку "Загрузка"
3. Перетащите APK файл или выберите через кнопку
4. Отредактируйте метаданные при необходимости
5. Выберите трек (alpha/beta/production)
6. Сгенерируйте или введите список изменений
7. Нажмите "Загрузить"

### История загрузок

- Просмотр всех предыдущих загрузок
- Фильтрация по статусу и треку
- Поиск по названию версии
- Детальная информация о каждой загрузке

### Настройки

- Конфигурация RuStore API
- Настройка LLM для генерации ченджлогов
- Тестирование соединения

## API Endpoints

Основные endpoints backend API:

- `POST /api/apk/validate` — Валидация APK
- `POST /api/upload` — Загрузка в RuStore
- `GET /api/history/` — История загрузок
- `POST /api/llm/generate-changelog` — Генерация ченджлога
- `GET /api/settings` — Настройки приложения

Подробная документация API доступна в `server/README.md` или через Swagger UI.

## Разработка

### Структура проекта

```
PushAppToRuStore/
├── client/              # Frontend (React + TypeScript)
│   ├── src/
│   │   ├── components/  # React компоненты
│   │   ├── services/    # API клиент
│   │   └── types/       # TypeScript типы
│   └── package.json
├── server/              # Backend (FastAPI + Python)
│   ├── api/             # API обработчики
│   ├── models/          # Pydantic модели
│   ├── services/        # Бизнес-логика
│   └── requirements.txt
└── README.md            # Этот файл
```

### Добавление новых функций

1. Backend: создайте Pydantic модели в `server/models/`
2. Backend: реализуйте бизнес-логику в `server/services/`
3. Backend: добавьте API route в `server/api/`
4. Frontend: добавьте TypeScript типы в `client/src/types/`
5. Frontend: реализуйте API методы в `client/src/services/`
6. Frontend: создайте UI компоненты в `client/src/components/`

## Troubleshooting

### Проблемы с Backend

**ImportError: No module named 'androguard'**
```bash
cd server
pip install -r requirements.txt
```

**Port already in use**
Измените `APP_PORT` в `server/.env`

### Проблемы с Frontend

**CORS errors**
Убедитесь, что backend запущен и CORS настроен правильно в `server/main.py`

**API connection failed**
Проверьте, что backend доступен на `http://localhost:8000`

## Дополнительная информация

- [Frontend документация](./client/README.md)
- [Backend документация](./server/README.md)
- [API спецификация](./API_SPEC.md)
- [Техническая спецификация](./SPEC.md)

## Лицензия

MIT

## Поддержка

Для вопросов и предложений создавайте issues в репозитории проекта.
