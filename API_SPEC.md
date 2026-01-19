# API Specification: Backend ↔ Frontend

## Base URL
```
http://localhost:8000/api
```

## Authentication
Локальное приложение, аутентификация не требуется.

---

## 1. APK Management

### 1.1 Validate APK
**POST** `/apk/validate`

Валидирует APK файл и извлекает метаданные.

**Request**: Multipart/form-data
- `file`: APK binary

**Response**: `200 OK`
```json
{
  "valid": true,
  "metadata": {
    "versionName": "1.0.0",
    "versionCode": 1,
    "packageName": "com.example.app",
    "minSdkVersion": 21,
    "targetSdkVersion": 33,
    "signature": {
      "valid": true,
      "certificateFingerprint": "SHA256:ABC123..."
    }
  },
  "warnings": [],
  "errors": []
}
```

**Response**: `400 Bad Request`
```json
{
  "valid": false,
  "errors": [
    {
      "code": "INVALID_APK_FORMAT",
      "message": "File is not a valid APK",
      "details": "..."
    }
  ]
}
```

---

### 1.2 Check Version Conflict
**GET** `/apk/check-version?versionCode=1&packageName=com.example.app`

Проверяет конфликты versionCode с предыдущими загрузками.

**Response**: `200 OK`
```json
{
  "conflict": false,
  "suggestedVersionCode": null,
  "previousUploads": [
    {
      "id": "uuid-1",
      "versionName": "0.9.0",
      "versionCode": 1,
      "timestamp": "2025-01-15T10:00:00Z"
    }
  ]
}
```

**Response** (при конфликте): `200 OK`
```json
{
  "conflict": true,
  "suggestedVersionCode": 2,
  "previousUploads": [...]
}
```

---

## 2. Upload Flow

### 2.1 Upload to RuStore
**POST** `/upload`

Загружает APK в RuStore с метаданными.

**Request**: `application/json`
```json
{
  "apkPath": "/path/to/app-release.apk",
  "versionName": "1.0.0",
  "versionCode": 1,
  "track": "production",
  "changelog": "- Added new feature\n- Fixed bug",
  "notes": "Optional notes"
}
```

**Response**: `200 OK`
```json
{
  "success": true,
  "uploadId": "upload_123",
  "rustoreUrl": "https://console.rustore.ru/apps/456/uploads/123",
  "status": "uploaded",
  "message": "APK uploaded successfully"
}
```

**Response**: `400/401/403/409/422/500`
```json
{
  "success": false,
  "error": {
    "code": "RUSTORE_API_ERROR",
    "message": "Failed to upload to RuStore",
    "details": "API returned 409: Duplicate versionCode",
    "suggestion": "Try incrementing versionCode or use a different track"
  }
}
```

---

### 2.2 Get Upload Status (Polling)
**GET** `/upload/status/{uploadId}`

Проверяет статус загрузки (для длительных операций).

**Response**: `200 OK`
```json
{
  "uploadId": "upload_123",
  "status": "processing",
  "progress": 75,
  "stage": "Uploading to RuStore...",
  "startedAt": "2025-01-18T10:30:00Z",
  "estimatedCompletion": "2025-01-18T10:31:00Z"
}
```

---

## 3. History Management

### 3.1 Get Upload History
**GET** `/history?status=success&track=production&search=1.0.0&from=2025-01-01&to=2025-01-31&limit=50&offset=0`

Получает историю загрузок с фильтрацией.

**Query Parameters**:
- `status`: `success | error | all` (default: `all`)
- `track`: `alpha | beta | production | all` (default: `all`)
- `search`: поиск по versionName/APK name (optional)
- `from`: дата начала ISO 8601 (optional)
- `to`: дата окончания ISO 8601 (optional)
- `limit`: количество записей (default: `50`, max: `100`)
- `offset`: смещение для пагинации (default: `0`)

**Response**: `200 OK`
```json
{
  "total": 42,
  "items": [
    {
      "id": "uuid-1",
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
      "changelog": "- Added feature",
      "status": "success",
      "rustoreUrl": "https://console.rustore.ru/..."
    }
  ]
}
```

---

### 3.2 Get Upload Details
**GET** `/history/{uploadId}`

Получает детальную информацию о конкретной загрузке.

**Response**: `200 OK`
```json
{
  "id": "uuid-1",
  "timestamp": "2025-01-18T10:30:00Z",
  "apkFile": {
    "name": "app-release-1.0.0.apk",
    "path": "/path/to/apk",
    "sizeBytes": 12345678
  },
  "version": {
    "name": "1.0.0",
    "code": 1
  },
  "track": "production",
  "changelog": "- Added new feature\n- Fixed bug",
  "notes": "Optional notes",
  "status": "success",
  "rustoreUrl": "https://console.rustore.ru/...",
  "apiResponse": {
    "uploadId": "upload_123",
    "status": "uploaded"
  },
  "error": null,
  "gitInfo": {
    "commit": "abc123",
    "branch": "main",
    "tag": "v1.0.0"
  }
}
```

**Response**: `404 Not Found`
```json
{
  "error": "Upload not found"
}
```

---

## 4. LLM Integration

### 4.1 Generate Changelog
**POST** `/llm/generate-changelog`

Генерирует changelog через LLM на основе git diff.

**Request**: `application/json`
```json
{
  "apkPath": "/path/to/app-release.apk",
  "versionName": "1.0.0",
  "previousVersion": "0.9.0"
}
```

**Response**: `200 OK`
```json
{
  "success": true,
  "changelog": "### New Features\n- Added user authentication\n\n### Bug Fixes\n- Fixed crash on startup\n\n### Improvements\n- Improved performance",
  "gitDiff": "diff --git a/...",
  "modelUsed": "gpt-4",
  "tokensUsed": 1234
}
```

**Response**: `503 Service Unavailable`
```json
{
  "success": false,
  "error": {
    "code": "LLM_API_ERROR",
    "message": "Failed to generate changelog",
    "details": "OpenAI API timeout"
  }
}
```

---

## 5. Settings Management

### 5.1 Get Settings
**GET** `/settings`

Получает текущие настройки (с маскированными ключами).

**Response**: `200 OK`
```json
{
  "rustore": {
    "apiKey": "sk-************",
    "companyId": "company_123",
    "appId": "app_456",
    "defaultTrack": "production"
  },
  "llm": {
    "provider": "openai",
    "baseUrl": "https://api.openai.com/v1",
    "apiKey": "sk-************",
    "model": "gpt-4"
  },
  "app": {
    "port": 8000,
    "logLevel": "INFO"
  }
}
```

---

### 5.2 Update Settings
**PUT** `/settings`

Обновляет настройки и перезаписывает `.env`.

**Request**: `application/json`
```json
{
  "rustore": {
    "apiKey": "sk-new-key",
    "companyId": "company_123",
    "appId": "app_456",
    "defaultTrack": "production"
  },
  "llm": {
    "provider": "openai",
    "baseUrl": "https://api.openai.com/v1",
    "apiKey": "sk-new-key",
    "model": "gpt-4"
  },
  "app": {
    "port": 8000,
    "logLevel": "INFO"
  }
}
```

**Response**: `200 OK`
```json
{
  "success": true,
  "message": "Settings saved. Restart required for some changes.",
  "restartRequired": false
}
```

**Response**: `400 Bad Request`
```json
{
  "success": false,
  "errors": [
    {
      "field": "rustore.apiKey",
      "message": "Invalid API key format"
    }
  ]
}
```

---

### 5.3 Test Connection
**POST** `/settings/test-connection`

Проверяет валидность настроек RuStore и LLM API.

**Request**: `application/json`
```json
{
  "service": "rustore",
  "config": {
    "apiKey": "sk-test",
    "companyId": "company_123",
    "appId": "app_456"
  }
}
```

**Response**: `200 OK`
```json
{
  "success": true,
  "service": "rustore",
  "message": "Connection successful",
  "details": {
    "companyName": "My Company",
    "appName": "My App"
  }
}
```

**Response**: `401 Unauthorized`
```json
{
  "success": false,
  "service": "rustore",
  "message": "Authentication failed",
  "details": "Invalid API key"
}
```

---

## 6. System

### 6.1 Health Check
**GET** `/health`

Проверка здоровья приложения.

**Response**: `200 OK`
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2025-01-18T10:30:00Z",
  "services": {
    "rustoreApi": "connected",
    "llmApi": "connected",
    "historyDb": "available"
  }
}
```

---

### 6.2 Get Application Info
**GET** `/info`

Информация о версии приложения.

**Response**: `200 OK`
```json
{
  "name": "RuStore APK Uploader",
  "version": "1.0.0",
  "buildDate": "2025-01-18",
  "license": "MIT",
  "repository": "https://github.com/..."
}
```

---

## 7. Logs

### 7.1 Get Logs
**GET** `/logs?level=INFO&limit=100`

Получает логи приложения.

**Query Parameters**:
- `level`: `DEBUG | INFO | WARNING | ERROR` (optional)
- `limit`: количество строк (default: `100`)

**Response**: `200 OK`
```json
{
  "logs": [
    {
      "timestamp": "2025-01-18T10:30:00Z",
      "level": "INFO",
      "message": "APK uploaded successfully",
      "context": {
        "uploadId": "upload_123",
        "version": "1.0.0"
      }
    }
  ]
}
```

---

## Error Response Format

Все ошибки следуют единому формату:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": "Additional details (optional)",
    "suggestion": "What to do (optional)"
  }
}
```

### Common Error Codes

| Code | Description |
|------|-------------|
| `INVALID_REQUEST` | Неверный формат запроса |
| `INVALID_APK` | Невалидный APK файл |
| `VERSION_CONFLICT` | Конфликт versionCode |
| `RUSTORE_API_ERROR` | Ошибка RuStore API |
| `LLM_API_ERROR` | Ошибка LLM API |
| `FILE_NOT_FOUND` | Файл не найден |
| `VALIDATION_ERROR` | Ошибка валидации данных |
| `INTERNAL_ERROR` | Внутренняя ошибка сервера |

---

## WebSocket Events (опционально, для real-time обновлений)

Для real-time прогресса загрузки можно использовать WebSocket:

### Подключение
```
ws://localhost:8000/ws/upload/{uploadId}
```

### Events от сервера
```json
{
  "type": "progress",
  "stage": "uploading",
  "progress": 45,
  "message": "Uploading to RuStore..."
}
```

```json
{
  "type": "complete",
  "status": "success",
  "rustoreUrl": "https://console.rustore.ru/..."
}
```

```json
{
  "type": "error",
  "error": {
    "code": "RUSTORE_API_ERROR",
    "message": "Upload failed"
  }
}
```
