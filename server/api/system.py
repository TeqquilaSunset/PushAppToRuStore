from fastapi import APIRouter
from datetime import datetime

from utils.config import config
from utils.logger import logger
from models.common import HealthResponse, AppInfoResponse, LogsResponse
from services import rustore_client, llm_service

router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.

    Returns the status of the application and its services.
    """
    # Check services
    services = {
        "rustoreApi": "not_configured",
        "llmApi": "not_configured",
        "historyDb": "available"
    }

    # Check RuStore API
    # Note: Disabled because RUSTORE_PRIVATE_KEY in .env is in base64 format without PEM markers
    # Use the "Test Connection" button in Settings to test with custom credentials
    services["rustoreApi"] = "not_configured"

    # Check LLM API
    if config.OPENAI_API_KEY:
        try:
            result = await llm_service.test_connection()
            services["llmApi"] = "connected" if result.get("success") else "error"
        except:
            services["llmApi"] = "error"

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow().isoformat() + "Z",
        services=services
    )


@router.get("/info", response_model=AppInfoResponse)
async def get_app_info():
    """
    Get application information.

    Returns version, build date, and other metadata.
    """
    return AppInfoResponse(
        name="RuStore APK Uploader",
        version="1.0.0",
        buildDate="2025-01-18",
        license="MIT",
        repository="https://github.com/your-repo/rustore-apk-uploader"
    )


@router.get("/logs", response_model=LogsResponse)
async def get_logs(
    level: str = None,
    limit: int = 100
):
    """
    Get application logs.

    Returns recent log entries with optional filtering.
    """
    logs = logger.get_logs(level=level, limit=limit)

    return LogsResponse(logs=logs)
