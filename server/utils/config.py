import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load .env file
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)


class Config:
    """Application configuration loaded from environment variables."""

    # RuStore API (New - JWE based)
    RUSTORE_PRIVATE_KEY: Optional[str] = os.getenv("RUSTORE_PRIVATE_KEY")
    RUSTORE_KEY_ID: Optional[str] = os.getenv("RUSTORE_KEY_ID")
    RUSTORE_APP_ID: str = os.getenv("RUSTORE_APP_ID", "")
    RUSTORE_BASE_URL: str = os.getenv("RUSTORE_BASE_URL", "https://public-api.rustore.ru/public/v1")
    RUSTORE_AUTH_URL: str = os.getenv("RUSTORE_AUTH_URL", "https://public-api.rustore.ru/public/auth")

    # RuStore API (Old - for backward compatibility)
    RUSTORE_API_KEY: str = os.getenv("RUSTORE_API_KEY", "")
    RUSTORE_COMPANY_ID: str = os.getenv("RUSTORE_COMPANY_ID", "")

    # LLM API
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4")

    # Application
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    HISTORY_FILE: Path = BASE_DIR / "uploads_history.json"
    LOG_FILE: Path = BASE_DIR / "app.log"

    @classmethod
    def get_rustore_config(cls) -> dict:
        """Get RuStore configuration for API responses."""
        has_private_key = bool(cls.RUSTORE_PRIVATE_KEY and len(cls.RUSTORE_PRIVATE_KEY) > 10)
        return {
            "privateKey": "",  # Never send actual key to frontend for security
            "hasPrivateKey": has_private_key,  # Flag to indicate key is configured
            "keyId": cls.RUSTORE_KEY_ID or "",
            "appId": cls.RUSTORE_APP_ID,
            "defaultTrack": "production"
        }

    @classmethod
    def get_llm_config(cls) -> dict:
        """Get LLM configuration for API responses."""
        return {
            "provider": "openai",
            "baseUrl": cls.OPENAI_BASE_URL,
            "apiKey": cls._mask_api_key(cls.OPENAI_API_KEY or ""),
            "model": cls.OPENAI_MODEL
        }

    @classmethod
    def get_app_config(cls) -> dict:
        """Get application configuration for API responses."""
        return {
            "port": cls.APP_PORT,
            "logLevel": cls.LOG_LEVEL
        }

    @staticmethod
    def _mask_api_key(key: str) -> str:
        """Mask API key for display purposes."""
        if len(key) <= 8:
            return "sk-********"
        return f"{key[:7]}{'*' * (len(key) - 11)}{key[-4:]}"

    @classmethod
    def update_rustore_config(cls, private_key: str, key_id: str, app_id: str, default_track: str = "production"):
        """Update RuStore configuration. Skip private_key if empty (not changed by user)."""
        if private_key:  # Only update if user provided a new key
            cls.RUSTORE_PRIVATE_KEY = private_key
        cls.RUSTORE_KEY_ID = key_id
        cls.RUSTORE_APP_ID = app_id

    @classmethod
    def update_llm_config(cls, api_key: str, base_url: str, model: str):
        """Update LLM configuration."""
        cls.OPENAI_API_KEY = api_key
        cls.OPENAI_BASE_URL = base_url
        cls.OPENAI_MODEL = model

    @classmethod
    def save_to_env(cls, updates: dict):
        """Save configuration updates to .env file and reload config."""
        env_path = cls.BASE_DIR / ".env"
        lines = []

        # Read existing file
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                lines = f.readlines()

        # Update values
        keys_to_update = {}
        if "rustore" in updates:
            r = updates["rustore"]
            private_key = r.get("privateKey", "")
            # Only update private key if user provided a new value (non-empty)
            if private_key:
                keys_to_update["RUSTORE_PRIVATE_KEY"] = private_key
            keys_to_update.update({
                "RUSTORE_KEY_ID": r.get("keyId", ""),
                "RUSTORE_APP_ID": r.get("appId", "")
            })
        if "llm" in updates:
            l = updates["llm"]
            keys_to_update.update({
                "OPENAI_API_KEY": l.get("apiKey", ""),
                "OPENAI_BASE_URL": l.get("baseUrl", ""),
                "OPENAI_MODEL": l.get("model", "")
            })
        if "app" in updates:
            a = updates["app"]
            keys_to_update.update({
                "APP_PORT": str(a.get("port", 8000)),
                "LOG_LEVEL": a.get("logLevel", "INFO")
            })

        # Rewrite file
        updated_keys = set()
        with open(env_path, "w", encoding="utf-8") as f:
            for line in lines:
                stripped = line.strip()
                if "=" in stripped and not stripped.startswith("#"):
                    key = stripped.split("=")[0]
                    if key in keys_to_update:
                        f.write(f"{key}={keys_to_update[key]}\n")
                        updated_keys.add(key)
                        continue
                f.write(line)

            # Add new keys
            for key, value in keys_to_update.items():
                if key not in updated_keys:
                    f.write(f"{key}={value}\n")

        # Reload configuration from .env to keep in-memory values in sync
        cls._reload_from_env()

    @classmethod
    def _reload_from_env(cls):
        """Reload configuration values from .env file."""
        from dotenv import load_dotenv

        env_path = cls.BASE_DIR / ".env"
        load_dotenv(env_path, override=True)

        # Update in-memory values
        cls.RUSTORE_PRIVATE_KEY = os.getenv("RUSTORE_PRIVATE_KEY")
        cls.RUSTORE_KEY_ID = os.getenv("RUSTORE_KEY_ID")
        cls.RUSTORE_APP_ID = os.getenv("RUSTORE_APP_ID", "")
        cls.RUSTORE_BASE_URL = os.getenv("RUSTORE_BASE_URL", "https://public-api.rustore.ru/public/v1")
        cls.RUSTORE_AUTH_URL = os.getenv("RUSTORE_AUTH_URL", "https://public-api.rustore.ru/public/auth")
        cls.RUSTORE_API_KEY = os.getenv("RUSTORE_API_KEY", "")
        cls.RUSTORE_COMPANY_ID = os.getenv("RUSTORE_COMPANY_ID", "")
        cls.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
        cls.OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        cls.OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4")
        cls.APP_PORT = int(os.getenv("APP_PORT", "8000"))
        cls.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")


config = Config()
