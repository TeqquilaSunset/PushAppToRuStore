from fastapi import APIRouter, HTTPException

from utils.config import config
from utils.logger import logger
from models.settings import (
    SettingsResponse,
    UpdateSettingsRequest,
    UpdateSettingsResponse,
    TestConnectionRequest,
    TestConnectionResponse
)
from services import rustore_client, llm_service
from services.rustore_client_v3 import RuStoreClientCustom

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("/", response_model=SettingsResponse)
async def get_settings():
    """
    Get current application settings.

    Returns masked API keys for security.
    """
    logger.info("Fetching settings")

    return SettingsResponse(
        rustore=config.get_rustore_config(),
        llm=config.get_llm_config(),
        app=config.get_app_config()
    )


@router.put("/", response_model=UpdateSettingsResponse)
async def update_settings(request: UpdateSettingsRequest):
    """
    Update application settings.

    Saves settings to .env file. Some changes may require restart.
    """
    logger.info("Updating settings")

    try:
        restart_required = False
        updates = {}

        # Update RuStore settings
        if request.rustore:
            config.update_rustore_config(
                private_key=request.rustore.privateKey,
                key_id=request.rustore.keyId,
                app_id=request.rustore.appId,
                default_track=request.rustore.defaultTrack
            )
            updates["rustore"] = request.rustore.model_dump()

        # Update LLM settings
        if request.llm:
            config.update_llm_config(
                api_key=request.llm.apiKey,
                base_url=request.llm.baseUrl,
                model=request.llm.model
            )
            updates["llm"] = request.llm.model_dump()

        # Update app settings
        if request.app:
            if request.app.port != config.APP_PORT:
                restart_required = True
            updates["app"] = request.app.model_dump()

        # Save to .env file
        config.save_to_env(updates)

        logger.info("Settings updated successfully")

        return UpdateSettingsResponse(
            success=True,
            message="Settings saved successfully",
            restartRequired=restart_required
        )

    except Exception as e:
        logger.error(f"Error updating settings: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update settings: {str(e)}"
        )


@router.post("/test-connection", response_model=TestConnectionResponse)
async def test_connection(request: TestConnectionRequest):
    """
    Test connection to external services (RuStore, LLM).

    Validates API credentials and connectivity.
    """
    logger.info(f"[TEST-CONNECTION] Starting connection test for service: {request.service}")
    logger.debug(f"[TEST-CONNECTION] Request config keys: {list(request.config.keys())}")

    if request.service == "rustore":
        logger.info("[TEST-CONNECTION] Testing RuStore API connection")

        # Log received credentials (without exposing full key)
        private_key = request.config.get("privateKey", "")
        key_id = request.config.get("keyId", "")
        app_id = request.config.get("appId", "")

        logger.info(f"[TEST-CONNECTION] RuStore credentials:")
        logger.info(f"  - Key ID: {key_id}")
        logger.info(f"  - App ID: {app_id}")
        logger.info(f"  - Private Key length: {len(private_key)} characters")
        logger.info(f"  - Private Key prefix: {private_key[:20]}...{private_key[-20:] if len(private_key) > 40 else private_key}")

        if not private_key or not key_id:
            logger.error("[TEST-CONNECTION] Missing required credentials")
            return TestConnectionResponse(
                service="rustore",
                success=False,
                message="Private key and Key ID are required",
                details={"error": "Missing credentials"}
            )

        # Create temporary auth instance with test credentials
        from services.rustore_auth import RuStoreAuth

        logger.debug("[TEST-CONNECTION] Creating temporary auth instance with test credentials")
        temp_auth = RuStoreAuth(private_key_pem=private_key, key_id=key_id)

        # Create temporary client with test auth
        temp_client = RuStoreClientCustom(auth=temp_auth, app_id=app_id, base_url=config.RUSTORE_BASE_URL)

        logger.info("[TEST-CONNECTION] Calling RuStore client test_connection()...")
        result = await temp_client.test_connection()

        logger.info(f"[TEST-CONNECTION] RuStore client returned: success={result.get('success')}")
        if result.get("success"):
            logger.info(f"[TEST-CONNECTION] RuStore connection successful: {result.get('message')}")
            logger.debug(f"[TEST-CONNECTION] Details: {result.get('details')}")
        else:
            logger.error(f"[TEST-CONNECTION] RuStore connection failed: {result.get('message')}")
            logger.error(f"[TEST-CONNECTION] Error details: {result.get('details')}")

        return TestConnectionResponse(
            service="rustore",
            **result
        )

    elif request.service == "llm":
        logger.info("[TEST-CONNECTION] Testing LLM API connection")

        # Create temporary LLM service with test credentials
        from openai import AsyncOpenAI

        temp_config = request.config
        api_key = temp_config.get("apiKey", "")
        base_url = temp_config.get("baseUrl", config.OPENAI_BASE_URL)
        model = temp_config.get("model", config.OPENAI_MODEL)

        logger.info(f"[TEST-CONNECTION] LLM credentials:")
        logger.info(f"  - Base URL: {base_url}")
        logger.info(f"  - Model: {model}")
        logger.info(f"  - API Key length: {len(api_key)} characters")
        logger.info(f"  - API Key prefix: {api_key[:7]}...{api_key[-4:]}")

        client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url
        )

        logger.info("[TEST-CONNECTION] Sending test request to LLM API...")

        try:
            response = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )

            logger.info("[TEST-CONNECTION] LLM API connection successful")
            logger.debug(f"[TEST-CONNECTION] Response: {response.model_dump_json(indent=2)}")

            return TestConnectionResponse(
                success=True,
                service="llm",
                message="Connection successful",
                details={
                    "model": model,
                    "provider": "openai",
                    "base_url": base_url
                }
            )

        except Exception as e:
            logger.error(f"[TEST-CONNECTION] LLM API connection test failed: {str(e)}", exc_info=True)
            logger.error(f"[TEST-CONNECTION] Exception type: {type(e).__name__}")
            return TestConnectionResponse(
                success=False,
                service="llm",
                message="Connection failed",
                details={"error": str(e), "exception_type": type(e).__name__}
            )

    else:
        logger.error(f"[TEST-CONNECTION] Unknown service: {request.service}")
        raise HTTPException(
            status_code=400,
            detail=f"Unknown service: {request.service}"
        )
