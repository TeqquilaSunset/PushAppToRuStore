# RuStore APK Uploader - Server

Server-side implementation of the RuStore APK Uploader application with JWE token authentication.

## Features

- **APK Validation**: Parse and validate Android APK files using Androguard
- **RuStore Integration**: Upload APKs to RuStore Console via official API with JWE authentication
- **JWE Token Authentication**: RSA-SHA512 signature based authentication
- **History Management**: Track all uploads in local JSON database
- **LLM Integration**: Generate changelogs using OpenAI-compatible APIs
- **Git Integration**: Analyze git diff for changelog generation

## Quick Start

### Prerequisites

- Python 3.8+
- RuStore developer account with at least one published application
- Generated API keys in RuStore Console (see [RuStore Setup](RUSTORE_SETUP.md))

### Installation

1. **Install dependencies**:

```bash
pip install -r requirements.txt
```

2. **Configure environment**:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# RuStore API Credentials
RUSTORE_PRIVATE_KEY=-----BEGIN RSA PRIVATE KEY-----
...your private key from RuStore Console...
-----END RSA PRIVATE KEY-----

RUSTORE_KEY_ID=your_key_id_here  # ID from API keys table
RUSTORE_APP_ID=com.example.appname  # Package name of your app
RUSTORE_BASE_URL=https://public-api.rustore.ru/public

# LLM API Credentials (optional)
OPENAI_API_KEY=sk-your_openai_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# Application Settings
APP_PORT=8000
LOG_LEVEL=INFO
```

**Important**: Get your private key and key ID from RuStore Console:
1. Open RuStore Console → **API RuStore**
2. Find your key in the table
3. Copy the **Key ID** and **Private Key** (shown only once!)
4. See [RUSTORE_SETUP.md](RUSTORE_SETUP.md) for detailed instructions

### Running

Development mode (with auto-reload):

```bash
python main.py
```

Production mode:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --workers 4
```

The server will start on `http://localhost:8000`.

API documentation available at:
- Swagger UI: `http://localhost:8000/api/docs`
- ReDoc: `http://localhost:8000/api/redoc`

## Project Structure

```
server/
├── api/                    # FastAPI route handlers
│   ├── apk.py             # APK validation endpoints
│   ├── upload.py          # Upload endpoints
│   ├── history.py         # History endpoints
│   ├── llm.py             # LLM endpoints
│   ├── settings.py        # Settings endpoints
│   └── system.py          # Health check & system info
├── models/                 # Pydantic models for API
│   ├── apk.py
│   ├── upload.py
│   ├── history.py
│   ├── settings.py
│   ├── llm.py
│   └── common.py
├── services/               # Business logic layer
│   ├── apk_service.py     # APK validation with Androguard
│   ├── rustore_auth.py    # JWE token & RSA-SHA512 signature
│   ├── rustore_client_v3.py # RuStore API client
│   ├── llm_service.py     # LLM integration
│   └── history_service.py # History management
├── utils/                  # Utilities
│   ├── config.py          # Configuration from .env
│   └── logger.py          # Structured logging
├── main.py                 # FastAPI application entry point
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
├── README.md              # This file
└── RUSTORE_SETUP.md       # RuStore API setup guide
```

## RuStore API Architecture

### Authentication Flow

```
┌─────────────────┐
│  API Request    │
└────────┬────────┘
         │
         ▼
┌─────────────────────┐
│ RuStoreClient       │
│ (v3 with JWE)       │
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│ RuStoreAuth         │
│ 1. Create message:  │
│    keyId + timestamp │
│ 2. SHA512 hash      │
│ 3. RSA sign         │
│ 4. Base64 encode    │
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│ POST /public/auth   │
│ Returns: JWE token  │
│ (15 min TTL)        │
└─────────────────────┘
```

### Upload Process

1. **Create Version Draft** - `POST /v1/application/{package}/version`
2. **Upload APK** - `POST /v1/application/{package}/version/{id}/uploadFile`
3. **Upload Images** (optional) - Icon and screenshots
4. **Submit for Moderation** - Manual or automatic

## API Endpoints

### APK Management

- `POST /api/apk/validate` - Validate APK file and extract metadata
- `GET /api/apk/check-version` - Check version conflicts with history

### Upload

- `POST /api/upload` - Upload APK to RuStore (multi-step process)
- `GET /api/upload/status/{id}` - Get upload/moderation status

### History

- `GET /api/history/` - Get upload history with filters
- `GET /api/history/{id}` - Get detailed upload information

### LLM

- `POST /api/llm/generate-changelog` - Generate changelog from git diff

### Settings

- `GET /api/settings` - Get current application settings
- `PUT /api/settings` - Update settings (with .env rewrite)
- `POST /api/settings/test-connection` - Test RuStore and LLM API connections

### System

- `GET /api/health` - Health check with service status
- `GET /api/info` - Application version and metadata
- `GET /api/logs` - Application logs (with filtering)

## Data Files

- **uploads_history.json**: Local database of all uploads (JSON format, auto-created)
- **app.log**: Application logs with rotation (10MB max, 3 files)

## Development

### Adding New Endpoints

1. Create Pydantic models in `models/`
2. Implement business logic in `services/`
3. Create route handler in `api/`
4. Register router in `api/__init__.py`

### Code Style

- Use type hints for all functions
- Add docstrings to all public methods
- Log important operations with `logger.info/error/warning`
- Return structured error responses

### Testing

Test endpoints via Swagger UI at `http://localhost:8000/api/docs`

## Troubleshooting

### ImportError: No module named 'androguard' or 'cryptography'

Install missing dependencies:
```bash
pip install -r requirements.txt
```

### RuStore API authentication failed

Check your `.env` configuration:
- `RUSTORE_PRIVATE_KEY` must include `-----BEGIN/END RSA PRIVATE KEY-----` markers
- `RUSTORE_KEY_ID` must match the ID in RuStore Console
- `RUSTORE_APP_ID` must be the **package name** (e.g., `com.example.app`), NOT numeric ID

See [RUSTORE_SETUP.md](RUSTORE_SETUP.md) for detailed setup instructions.

### Error: "Private key not configured"

1. Check that `.env` file exists in `server/` directory
2. Verify `RUSTORE_PRIVATE_KEY` has the complete key with all lines
3. Ensure key format includes PEM markers

### JWE token generation fails

Possible causes:
- System time is off by more than 60 seconds (sync your clock)
- Private key format is incorrect
- Key ID doesn't match the key used for signature

### LLM not working

Ensure `OPENAI_API_KEY` is set in `.env` for changelog generation (optional feature).

### Port already in use

Change `APP_PORT` in `.env`:
```env
APP_PORT=8001
```

## Dependencies

Main dependencies:
- **fastapi** - Web framework
- **uvicorn** - ASGI server
- **androguard** - APK parsing and validation
- **cryptography** - RSA signature for JWE auth
- **aiohttp** - Async HTTP client
- **openai** - LLM API client
- **pydantic** - Data validation

Full list in `requirements.txt`.

## Security Notes

- Private keys are **never logged** or exposed in API responses
- API keys are masked in settings UI
- JWE tokens are cached in-memory only (cleared on restart)
- Server binds to `127.0.0.1` by default (localhost only)

## Related Documentation

- [RuStore Setup Guide](RUSTORE_SETUP.md) - Detailed RuStore API configuration
- [API_SPEC.md](../API_SPEC.md) - Backend API specification
- [SPEC.md](../SPEC.md) - Full application specification
- [RuStore API Documentation](https://www.rustore.ru/help/work-with-rustore-api) - Official docs

## License

MIT

## Support

For issues and questions:
- Check [RUSTORE_SETUP.md](RUSTORE_SETUP.md) for RuStore-specific problems
- Review logs in `app.log` for detailed error information
- Open an issue on GitHub with error details and logs
