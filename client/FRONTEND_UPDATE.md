# Frontend Updates - New Features

## Новые функции, добавленные на основе server/README.md

### 1. ✅ Application Logs Viewer
**Файл**: `client/src/components/AppLogs.tsx`

Новая вкладка "Logs" для просмотра логов приложения с возможностями:
- **Фильтрация по уровню**: DEBUG, INFO, WARNING, ERROR
- **Поиск**: Поиск по сообщению и контексту
- **Лимит записей**: 50, 100, 200, 500, 1000 записей
- **Автообновление**: Кнопка Refresh для перезагрузки логов
- **Подсветка ошибок**: ERROR записи подсвечиваются красным
- **Детальный контекст**: Просмотр JSON контекста для каждой записи

**API**: `GET /api/logs`

### 2. ✅ Dynamic Application Info
**Файл**: `client/src/components/Help.tsx` (раздел "About")

Реальная информация о приложении загружается с сервера:
- Название приложения
- Версия
- Дата сборки
- Лицензия
- Ссылка на репозиторий

**API**: `GET /api/info`

### 3. ✅ Enhanced Help Documentation
**Файл**: `client/src/components/Help.tsx`

Добавлен новый раздел "Application Logs" с описанием:
- Какие логи доступны
- Как использовать вкладку Logs
- Где хранятся логи на сервере

## Обновленная навигация

```
┌─────────────────────────────────────────────┐
│  RuStore APK Uploader     [🔌 Connecting...] │
├─────────────────────────────────────────────┤
│  [Upload]  [History]  [Logs]                 │  ← Новая вкладка Logs
├─────────────────────────────────────────────┤
│                                             │
│  Content                                    │
│                                             │
└─────────────────────────────────────────────┘
```

## Использование API endpoints

Все API endpoints из server/README.md теперь реализованы:

### ✅ APK Management
- `POST /api/apk/validate` - Валидация APK
- `GET /api/apk/check-version` - Проверка версии

### ✅ Upload
- `POST /api/upload` - Загрузка APK
- `GET /api/upload/status/{id}` - Статус загрузки

### ✅ History
- `GET /api/history/` - История загрузок
- `GET /api/history/{id}` - Детали загрузки

### ✅ LLM
- `POST /api/llm/generate-changelog` - Генерация changelog

### ✅ Settings
- `GET /api/settings` - Получить настройки
- `PUT /api/settings` - Обновить настройки
- `POST /api/settings/test-connection` - Тест соединения

### ✅ System
- `GET /api/health` - Проверка здоровья ✨ (автопроверка каждые 10-30 сек)
- `GET /api/info` - Информация о приложении ✨ (теперь используется в Help)
- `GET /api/logs` - Логи приложения ✨ (новая вкладка Logs)

## Требования к серверу

Для работы всех функций сервер должен реализовывать:
1. Health check endpoint
2. App info endpoint
3. Logs endpoint с фильтрацией

Все эти endpoints уже описаны в `API_SPEC.md` и реализованы в `server/`.

## Запуск

```bash
cd client
npm install
npm run dev
```

Приложение будет доступно на `http://localhost:3000`
