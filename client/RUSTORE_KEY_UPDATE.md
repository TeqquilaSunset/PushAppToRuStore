# RuStore Key Fields Update

## Изменения в настройках RuStore

Обновлены поля настроек RuStore в соответствии с server/README.md и JWE аутентификацией.

### Что изменилось:

#### ❌ Старые поля (неправильные):
- `apiKey` - не используется в RuStore API
- `companyId` - не используется в RuStore API

#### ✅ Новые поля (правильные):
- **`privateKey`** - RSA private key из RuStore Console
- **`keyId`** - ID ключа из таблицы API ключей RuStore
- **`appId`** - Package имя приложения (например, `com.example.appname`)

### Измененные файлы:

1. **`src/types/api.ts`**
   - Обновлен интерфейс `Settings`
   - Обновлен интерфейс `UpdateSettingsRequest`
   - Изменены поля: `apiKey` → `privateKey`, `companyId` → `keyId`

2. **`src/components/Settings.tsx`**
   - Обновлено начальное состояние `localSettings`
   - Изменены поля ввода:
     - "API Key" → "Private Key" (multiline TextField, 4 строки)
     - "Company ID" → "Key ID"
     - "App ID" → "App Package Name"
   - Обновлен `handleTestConnection` для передачи правильных полей
   - Добавлено описание где взять ключи
   - Валидация: кнопка Test требует и `privateKey`, и `keyId`

3. **`src/components/Help.tsx`**
   - Обновлен раздел "Getting Started":
     - Инструкция по получению ключей из RuStore Console
     - Предупреждение что Private Key показывается только один раз
     - Добавлен Alert с важной информацией
   - Добавлены новые разделы в Troubleshooting:
     - "Where do I get RuStore API credentials?"
     - "JWE token generation fails"
   - Обновлен раздел "Authentication failed" с деталями по полям

### Где взять ключи:

1. Открыть [RuStore Console](https://console.rustore.ru)
2. Перейти в раздел **API RuStore**
3. Найти ключ в таблице (или создать новый)
4. Скопировать **Key ID** (виден в таблице)
5. Скопировать **Private Key** (показывается только один раз!)

### Пример формата ключей:

```env
# В .env файле сервера:
RUSTORE_PRIVATE_KEY=-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA...
...много строк...
-----END RSA PRIVATE KEY-----

RUSTORE_KEY_ID=key_1234567890
RUSTORE_APP_ID=com.example.appname
```

### UI Settings:

```
┌─────────────────────────────────────────────┐
│ RuStore Configuration                       │
│                                             │
│ Private Key: [*                            ] │  ← multiline, 4 строки
│ ┌───────────────────────────────────────┐  │
│ │ -----BEGIN RSA PRIVATE KEY-----       │  │
│ │ MIIEpAIBAAKCAQEA...                  │  │
│ │ ...                                   │  │
│ │ -----END RSA PRIVATE KEY-----         │  │
│ └───────────────────────────────────────┘  │
│                                             │
│ Key ID: [key_1234567890                  ]  │
│                                             │
│ App Package Name: [com.example.appname   ]  │
│                                             │
│ Default Track: [Production ▼]               │
│                                             │
│ [Test Connection]                           │
│                                             │
│ ✓ Connection successful                     │
└─────────────────────────────────────────────┘
```

### Важные примечания:

1. **Private Key показывается только один раз** в RuStore Console - обязательно сохраните его!
2. Private Key должен включать `-----BEGIN/END RSA PRIVATE KEY-----` маркеры
3. Key ID должен точно соответствовать ID из таблицы API ключей
4. Package Name - это имя пакета приложения (не числовой ID!)
5. Используется RSA-SHA512 подпись для JWE токена аутентификации

### Совместимость с сервером:

Теперь фронтенд полностью соответствует серверной реализации из `server/README.md`:
- ✅ `RUSTORE_PRIVATE_KEY`
- ✅ `RUSTORE_KEY_ID`
- ✅ `RUSTORE_APP_ID`

Все настройки корректно передаются на сервер для JWE аутентификации.
