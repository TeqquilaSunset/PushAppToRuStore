"""
RuStore API Client with JWE Token Authentication

Based on official documentation:
- https://www.rustore.ru/help/work-with-rustore-api/api-authorization-process
- https://www.rustore.ru/help/work-with-rustore-api/api-upload-publication-app
"""

import aiohttp
import json
import time
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend
from jose import jwe
from base64 import b64encode, b64decode

from utils.config import config
from utils.logger import logger


class RuStoreClientV2:
    """
    Client for RuStore Public API with JWE token authentication.
    """

    def __init__(self):
        self.base_url = config.RUSTORE_BASE_URL
        self.private_key = self._load_private_key()
        self.key_id = getattr(config, 'RUSTORE_KEY_ID', None)
        self.app_id = config.RUSTORE_APP_ID
        self._token_cache = None
        self._token_expiry = None

    def _load_private_key(self):
        """Load RSA private key from config."""
        key_pem = getattr(config, 'RUSTORE_PRIVATE_KEY', None)

        if not key_pem:
            logger.warning("RuStore private key not configured")
            return None

        try:
            # Parse PEM format private key
            private_key = serialization.load_pem_private_key(
                key_pem.encode(),
                password=None,
                backend=default_backend()
            )
            logger.info("RuStore private key loaded successfully")
            return private_key
        except Exception as e:
            logger.error(f"Failed to load RuStore private key: {str(e)}")
            return None

    async def _get_auth_token(self) -> Optional[str]:
        """
        Generate JWE token for authentication.

        Token format: JWE with compact serialization
        Expires in 1 hour
        """
        if not self.private_key:
            return None

        # Check cache
        if self._token_cache and self._token_expiry and time.time() < self._token_expiry:
            return self._token_cache

        try:
            # Current timestamp for token
            now = int(time.time())
            expiry = now + 3600  # 1 hour

            # JWE payload
            payload = {
                "iss": self.key_id,  # Key ID from RuStore Console
                "sub": self.key_id,
                "aud": "rustore-public-api",
                "iat": now,
                "exp": expiry
            }

            # For now, use a simplified token format
            # TODO: Implement proper JWE with RSA encryption
            token = self._create_simple_token(payload)

            # Cache token
            self._token_cache = token
            self._token_expiry = expiry - 300  # Refresh 5 min before expiry

            logger.info("RuStore JWE token generated successfully")
            return token

        except Exception as e:
            logger.error(f"Failed to generate JWE token: {str(e)}", exc_info=True)
            return None

    def _create_simple_token(self, payload: dict) -> str:
        """
        Create a simple JWT token (placeholder for proper JWE).

        TODO: Replace with actual JWE encryption using RSA private key
        """
        import jwt

        # Sign with RSA private key
        token = jwt.encode(
            payload,
            self.private_key,
            algorithm="RS256",
            headers={"kid": self.key_id}
        )

        return token

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        files: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Make authenticated request to RuStore API.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Request body data
            files: Files to upload
            params: Query parameters

        Returns:
            Dict with response data
        """
        try:
            token = await self._get_auth_token()
            if not token:
                return {
                    "success": False,
                    "error": {
                        "code": "NO_TOKEN",
                        "message": "Failed to get authentication token",
                        "suggestion": "Check your private key configuration"
                    }
                }

            url = f"{self.base_url}{endpoint}"
            headers = {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json"
            }

            async with aiohttp.ClientSession() as session:
                async with session.request(
                    method,
                    url,
                    headers=headers,
                    json=data,
                    data=files,
                    params=params
                ) as response:
                    content_type = response.headers.get("Content-Type", "")

                    if response.status == 200 or response.status == 201:
                        if "application/json" in content_type:
                            return await response.json()
                        else:
                            return {
                                "success": True,
                                "data": await response.text()
                            }
                    else:
                        error_text = await response.text()
                        logger.error(f"API error {response.status}: {error_text}")
                        return {
                            "success": False,
                            "error": {
                                "code": f"HTTP_{response.status}",
                                "message": f"API request failed",
                                "details": error_text[:500]
                            }
                        }

        except Exception as e:
            logger.error(f"Request failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "REQUEST_ERROR",
                    "message": "Failed to make API request",
                    "details": str(e)
                }
            }

    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to RuStore API."""
        try:
            if not self.private_key:
                return {
                    "success": False,
                    "message": "Private key not configured",
                    "details": {"error": "Set RUSTORE_PRIVATE_KEY in .env file"}
                }

            # Try to get app list to verify connection
            result = await self._make_request("GET", "/v1/application")

            if result.get("success") or "data" in result:
                return {
                    "success": True,
                    "message": "Connection successful",
                    "details": {
                        "apps_count": len(result.get("data", {}).get("applications", [])),
                        "note": "Authentication working"
                    }
                }
            else:
                return {
                    "success": False,
                    "message": "Authentication failed",
                    "details": result.get("error", {})
                }

        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return {
                "success": False,
                "message": "Connection failed",
                "details": {"error": str(e)}
            }

    async def upload_apk(
        self,
        apk_path: str,
        version_name: str,
        version_code: int,
        track: str,
        changelog: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload APK to RuStore using the multi-step process.

        Steps:
        1. Create version draft
        2. Upload APK file
        3. (Optional) Upload images
        4. Submit for moderation

        Args:
            apk_path: Path to APK file
            version_name: Version name (e.g., "1.0.0")
            version_code: Version code
            track: Distribution track (alpha, beta, production)
            changelog: Optional changelog text

        Returns:
            Dict with upload result
        """
        try:
            apk_file = Path(apk_path)
            if not apk_file.exists():
                return {
                    "success": False,
                    "error": {
                        "code": "FILE_NOT_FOUND",
                        "message": "APK file not found",
                        "details": str(apk_path)
                    }
                }

            # Step 1: Create version draft
            logger.info(f"Creating version draft for {version_name}")

            draft_data = {
                "applicationId": self.app_id,
                "versionName": version_name,
                "versionCode": version_code
            }

            draft_result = await self._make_request(
                "POST",
                "/v1/application/:packageName/version",
                data=draft_data
            )

            if not draft_result.get("success"):
                return draft_result

            version_id = draft_result.get("data", {}).get("id")
            logger.info(f"Draft created: {version_id}")

            # Step 2: Upload APK file
            logger.info(f"Uploading APK file: {apk_file.name}")

            with open(apk_path, "rb") as f:
                apk_data = f.read()

            files_data = {
                "file": (apk_file.name, apk_data, "application/vnd.android.package-archive")
            }

            upload_result = await self._make_request(
                "POST",
                f"/v1/application/:packageName/version/{version_id}/uploadFile",
                files=files_data
            )

            if not upload_result.get("success"):
                return upload_result

            # Step 3: Submit for moderation
            logger.info("Submitting version for moderation")

            submit_result = await self._make_request(
                "POST",
                f"/v1/application/:packageName/version/{version_id}/publish",
                data={
                    "publishType": "manual"  # Requires manual approval after moderation
                }
            )

            if submit_result.get("success"):
                return {
                    "success": True,
                    "versionId": version_id,
                    "status": "submitted_for_moderation",
                    "rustoreUrl": f"https://console.rustore.ru/apps/{self.app_id}/versions/{version_id}",
                    "apiResponse": submit_result
                }
            else:
                return submit_result

        except Exception as e:
            logger.error(f"Upload failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "UPLOAD_ERROR",
                    "message": "Failed to upload APK",
                    "details": str(e)
                }
            }

    async def get_upload_status(self, upload_id: str) -> Dict[str, Any]:
        """
        Get version status from RuStore.

        Args:
            upload_id: Version ID

        Returns:
            Dict with status information
        """
        try:
            result = await self._make_request(
                "GET",
                f"/v1/application/:packageName/version/{upload_id}"
            )

            if result.get("success") or "data" in result:
                version_data = result.get("data", {})
                return {
                    "status": version_data.get("status", "unknown"),
                    "progress": 100 if version_data.get("status") == "PUBLISHED" else 0,
                    "stage": version_data.get("status", "Unknown")
                }
            else:
                return {
                    "status": "error",
                    "progress": 0,
                    "stage": "Error"
                }

        except Exception as e:
            logger.error(f"Failed to get status: {str(e)}")
            return {
                "status": "error",
                "progress": 0,
                "stage": "Error"
            }


# Create singleton instance
rustore_client_v2 = RuStoreClientV2()
