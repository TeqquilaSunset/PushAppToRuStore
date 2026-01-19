"""
RuStore API Client - Official Implementation

Uses proper JWE token authentication with RSA-SHA512 signature.
Based on official RuStore documentation: https://public-api.rustore.ru/public/v1
"""

import aiohttp
import asyncio
import io
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

from utils.config import config
from utils.logger import logger
from .rustore_auth import rustore_auth


class RuStoreClient:
    """
    Official RuStore API client with JWE authentication.
    """

    # Class-level lock to prevent concurrent uploads
    _upload_lock = asyncio.Lock()
    _current_status = {
        "active": False,
        "stage": "idle",
        "progress": 0,
        "message": "",
        "started_at": None
    }

    def __init__(self):
        # Use official base URL with /public/v1/ prefix
        base_url = config.RUSTORE_BASE_URL
        logger.debug(f"[RUSTORE-CLIENT] Initial base_url from config: '{base_url}'")

        # Ensure URL ends with /
        if not base_url.endswith('/'):
            base_url += '/'

        # Ensure /public/v1/ is in the URL
        if '/v1/' not in base_url:
            logger.debug(f"[RUSTORE-CLIENT] /v1/ not in URL, fixing...")
            if base_url.endswith('/public/'):
                base_url += 'v1/'
                logger.debug(f"[RUSTORE-CLIENT] Added v1/ after /public/")
            elif base_url.endswith('/public'):
                base_url += '/v1/'
                logger.debug(f"[RUSTORE-CLIENT] Added /v1/ after /public")
            else:
                # Fallback: append /public/v1/
                base_url = base_url.rstrip('/') + '/public/v1/'
                logger.debug(f"[RUSTORE-CLIENT] Appended /public/v1/ (fallback)")

        self.base_url = base_url

        self.app_id = config.RUSTORE_APP_ID
        self.auth = rustore_auth

        logger.info(f"[RUSTORE-CLIENT] Initialized with base URL: {self.base_url}")
        logger.info(f"[RUSTORE-CLIENT] App ID: {self.app_id}")

    @classmethod
    def _update_status(cls, stage: str, progress: int, message: str):
        """Update current upload status."""
        cls._current_status.update({
            "stage": stage,
            "progress": progress,
            "message": message
        })
        logger.info(f"[📊 UPLOAD STATUS] {progress}% - {stage}: {message}")

    @classmethod
    def get_current_status(cls) -> Dict[str, Any]:
        """Get current upload status."""
        return cls._current_status.copy()

    async def _acquire_upload_lock(self) -> bool:
        """Acquire upload lock with timeout."""
        try:
            # Wait up to 5 minutes to acquire lock
            await asyncio.wait_for(self._upload_lock.acquire(), timeout=300.0)

            self._current_status["active"] = True
            self._current_status["started_at"] = datetime.now().isoformat()
            self._update_status("initializing", 0, "Upload lock acquired")

            logger.info("🔒 [UPLOAD] Upload lock acquired - starting upload process")
            return True

        except asyncio.TimeoutError:
            logger.error("⏱️ [UPLOAD] Timeout waiting for upload lock - another upload is in progress")
            return False
        except Exception as e:
            logger.error(f"❌ [UPLOAD] Error acquiring upload lock: {str(e)}", exc_info=True)
            return False

    def _release_upload_lock(self):
        """Release upload lock."""
        try:
            if self._upload_lock.locked():
                self._upload_lock.release()

            self._current_status["active"] = False
            self._current_status["progress"] = 100
            self._current_status["stage"] = "completed"
            self._update_status("completed", 100, "Upload process completed")

            logger.info("🔓 [UPLOAD] Upload lock released")

        except Exception as e:
            logger.error(f"❌ [UPLOAD] Error releasing upload lock: {str(e)}", exc_info=True)

    async def _get_jwe_token(self, session: aiohttp.ClientSession) -> str:
        """Get valid JWE token for authentication."""
        return await self.auth.get_jwe_token(session)

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        files: Optional[Dict] = None,
        params: Optional[Dict] = None,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Make authenticated request to RuStore API with retry logic.

        Args:
            method: HTTP method
            endpoint: API endpoint (without base URL)
            data: Request body (JSON)
            files: Files to upload (multipart/form-data)
            params: Query parameters
            max_retries: Maximum number of retries for rate limit errors

        Returns:
            Dict with response data
        """
        logger.debug(f"[RUSTORE-CLIENT] Making request: {method} {endpoint}")
        logger.debug(f"[RUSTORE-CLIENT] Request data: {data}")
        logger.debug(f"[RUSTORE-CLIENT] Request params: {params}")

        for attempt in range(max_retries):
            try:
                async with aiohttp.ClientSession() as session:
                    # Get JWE token
                    logger.debug("[RUSTORE-CLIENT] Obtaining JWE token...")
                    token = await self._get_jwe_token(session)
                    logger.debug(f"[RUSTORE-CLIENT] JWE token obtained (length: {len(token)})")

                    # Fix double slash: strip leading slash from endpoint since base_url ends with /
                    url = f"{self.base_url}{endpoint.lstrip('/')}"
                    headers = {
                        "Public-Token": token,  # RuStore uses Public-Token header
                        "Accept": "application/json"
                    }

                    # Remove Content-Type for file uploads (aiohttp sets it automatically)
                    if files is None:
                        headers["Content-Type"] = "application/json"

                    logger.info(f"[RUSTORE-CLIENT] Sending {method} request to {url}")
                    logger.debug(f"[RUSTORE-CLIENT] Request headers: Public-Token={token[:20]}...{token[-20:]} (length: {len(token)})")

                    # Prepare request kwargs
                    request_kwargs = {
                        "headers": headers,
                        "params": params
                    }

                    # Add body data
                    if files is not None:
                        # Check if it's a FormData object or regular dict
                        if hasattr(files, '__class__') and files.__class__.__name__ == 'FormData':
                            # aiohttp FormData - use directly as data
                            request_kwargs["data"] = files
                        else:
                            # Regular dict with file data
                            request_kwargs["data"] = files
                    elif data is not None:
                        # For JSON data
                        request_kwargs["json"] = data

                    async with session.request(
                        method,
                        url,
                        **request_kwargs
                    ) as response:
                        content_type = response.headers.get("Content-Type", "")
                        request_ct = request_kwargs.get("headers", {}).get("Content-Type", "none")
                        logger.debug(f"[RUSTORE-CLIENT] Request Content-Type: {request_ct}")
                        logger.debug(f"[RUSTORE-CLIENT] Response status: {response.status}")
                        logger.debug(f"[RUSTORE-CLIENT] Response content-type: {content_type}")

                        if response.status in [200, 201, 204]:
                            if "application/json" in content_type:
                                result = await response.json()
                                logger.debug(f"[RUSTORE-CLIENT] Response JSON keys: {list(result.keys())}")
                                # Official API returns data in "body" field
                                return {"success": True, "data": result.get("body", result)}
                            else:
                                text = await response.text()
                                logger.debug(f"[RUSTORE-CLIENT] Response text length: {len(text)}")
                                return {"success": True, "data": text}
                        else:
                            error_text = await response.text()
                            logger.error(f"[RUSTORE-CLIENT] API error {response.status}: {error_text[:500]}")
                            logger.error(f"[RUSTORE-CLIENT] Full error response: {error_text}")

                            # Check for rate limit / concurrency errors
                            if "High concurrency usage" in error_text or "reduce concurrency" in error_text.lower():
                                if attempt < max_retries - 1:
                                    retry_delay = 5 * (attempt + 1)  # 5s, 10s, 15s
                                    logger.warning(f"⚠️ [RUSTORE-CLIENT] Rate limit hit, retrying in {retry_delay}s... (attempt {attempt + 1}/{max_retries})")
                                    await asyncio.sleep(retry_delay)
                                    continue
                                else:
                                    logger.error(f"❌ [RUSTORE-CLIENT] Max retries exceeded for rate limit error")
                                    return {
                                        "success": False,
                                        "error": {
                                            "code": "RATE_LIMIT_EXCEEDED",
                                            "message": "API rate limit exceeded. Please reduce concurrency.",
                                            "details": error_text[:500] if error_text else "Too many concurrent requests",
                                            "suggestion": "Wait a few minutes and try again"
                                        }
                                    }

                            return {
                                "success": False,
                                "error": {
                                    "code": f"HTTP_{response.status}",
                                    "message": f"API request failed with status {response.status}",
                                    "details": error_text[:500] if error_text else "No error details"
                                }
                            }

            except Exception as e:
                logger.error(f"[RUSTORE-CLIENT] Request failed: {str(e)}", exc_info=True)
                logger.error(f"[RUSTORE-CLIENT] Exception type: {type(e).__name__}")
                return {
                    "success": False,
                    "error": {
                        "code": "REQUEST_ERROR",
                        "message": "Failed to make API request",
                        "details": str(e)
                    }
                }

        return {
            "success": False,
            "error": {
                "code": "MAX_RETRIES_EXCEEDED",
                "message": "Maximum retry attempts exceeded",
                "details": "Could not complete request after multiple retries"
            }
        }

    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to RuStore API by getting app list."""
        logger.info("[RUSTORE-CLIENT] Starting connection test")
        logger.info(f"[RUSTORE-CLIENT] Base URL: {self.base_url}")
        logger.info(f"[RUSTORE-CLIENT] App ID: {self.app_id}")

        try:
            # Try to get application list
            logger.info("[RUSTORE-CLIENT] Requesting application list")
            result = await self._make_request("GET", "/application")

            logger.info(f"[RUSTORE-CLIENT] Request completed: success={result.get('success')}")

            if result.get("success"):
                data = result.get("data", {})
                apps = data.get("content", [])
                logger.info(f"[RUSTORE-CLIENT] Connection successful!")
                logger.info(f"[RUSTORE-CLIENT] Found {len(apps)} applications")
                if apps:
                    logger.debug(f"[RUSTORE-CLIENT] Applications: {[app.get('packageName', 'unknown') for app in apps[:5]]}")
                return {
                    "success": True,
                    "message": "Connection successful",
                    "details": {
                        "apps_count": len(apps),
                        "applications": apps,
                        "note": "Authentication working correctly"
                    }
                }
            else:
                error = result.get("error", {})
                logger.error(f"[RUSTORE-CLIENT] Connection failed")
                logger.error(f"[RUSTORE-CLIENT] Error code: {error.get('code')}")
                logger.error(f"[RUSTORE-CLIENT] Error message: {error.get('message')}")
                logger.error(f"[RUSTORE-CLIENT] Error details: {error.get('details')}")
                return {
                    "success": False,
                    "message": f"Connection failed: {error.get('message', 'Unknown error')}",
                    "details": error
                }

        except Exception as e:
            logger.error(f"[RUSTORE-CLIENT] Connection test failed with exception: {str(e)}", exc_info=True)
            logger.error(f"[RUSTORE-CLIENT] Exception type: {type(e).__name__}")
            return {
                "success": False,
                "message": "Connection failed",
                "details": {"error": str(e)}
            }

    async def create_version_draft(
        self,
        package_name: str,
        version_name: str,
        version_code: int,
        min_android_version: int = 21,
        whats_new: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a version draft.

        Official API endpoint:
        POST /public/v1/application/{packageName}/version

        Required parameters:
        - minAndroidVersion: number (1-168)

        Args:
            package_name: Package name (e.g., com.example.app)
            version_name: Version name (e.g., 1.0.0)
            version_code: Version code
            min_android_version: Minimum Android SDK version (default: 21)
            whats_new: Changelog text

        Returns:
            Dict with versionId in data field
        """
        try:
            logger.info(f"[RUSTORE-CLIENT] Creating draft for {package_name} v{version_name} ({version_code})")

            draft_data = {
                "minAndroidVersion": min_android_version
            }

            # Add optional whats_new if provided
            if whats_new:
                draft_data["whatsNew"] = whats_new

            logger.debug(f"[RUSTORE-CLIENT] Draft data: {draft_data}")

            result = await self._make_request(
                "POST",
                f"/application/{package_name}/version",
                data=draft_data
            )

            if result.get("success"):
                version_id = result.get("data")
                if version_id:
                    logger.info(f"[RUSTORE-CLIENT] Draft created with versionId: {version_id}")
                    return {"success": True, "versionId": version_id}
                else:
                    return {
                        "success": False,
                        "error": {
                            "code": "NO_VERSION_ID",
                            "message": "No versionId in response",
                            "details": result
                        }
                    }
            else:
                logger.error(f"[RUSTORE-CLIENT] Failed to create draft: {result}")
                return result

        except Exception as e:
            logger.error(f"[RUSTORE-CLIENT] Create draft failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "DRAFT_ERROR",
                    "message": "Failed to create version draft",
                    "details": str(e)
                }
            }

    async def upload_apk_file(
        self,
        package_name: str,
        version_id: int,
        apk_path: str,
        is_main_apk: bool = True,
        services_type: str = "Unknown"
    ) -> Dict[str, Any]:
        """
        Upload APK file to version draft.

        Official API endpoint:
        POST /public/v1/application/{packageName}/version/{versionId}/apk?isMainApk={isMainApk}&servicesType={servicesType}

        Required parameters:
        - isMainApk: boolean (true for main APK)
        - servicesType: string (Unknown or HMS)

        Args:
            package_name: Package name
            version_id: Version ID from draft creation
            apk_path: Path to APK file
            is_main_apk: True for main APK (default)
            services_type: Service type - Unknown or HMS (default: Unknown)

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

            logger.info(f"[RUSTORE-CLIENT] Uploading APK: {apk_file.name}")
            logger.info(f"[RUSTORE-CLIENT] APK size: {apk_file.stat().st_size / 1024 / 1024:.2f} MB")

            # Read APK file into BytesIO for aiohttp
            with open(apk_path, "rb") as f:
                apk_data = f.read()

            # Create file object for aiohttp (needs file-like object, not bytes)
            apk_file_obj = io.BytesIO(apk_data)

            # Use aiohttp's FormData for better control
            # Don't specify content_type - let aiohttp handle it
            from aiohttp import FormData

            form = FormData()
            form.add_field('file', apk_file_obj, filename=apk_file.name)

            files_data = form

            # Query parameters
            params = {
                "isMainApk": "true" if is_main_apk else "false",
                "servicesType": services_type
            }

            logger.debug(f"[RUSTORE-CLIENT] Upload params: {params}")

            result = await self._make_request(
                "POST",
                f"/application/{package_name}/version/{version_id}/apk",
                files=files_data,
                params=params
            )

            if result.get("success"):
                logger.info(f"[RUSTORE-CLIENT] APK uploaded successfully")
            else:
                logger.error(f"[RUSTORE-CLIENT] Failed to upload APK: {result}")

            return result

        except Exception as e:
            logger.error(f"[RUSTORE-CLIENT] APK upload failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "UPLOAD_ERROR",
                    "message": "Failed to upload APK file",
                    "details": str(e)
                }
            }

    async def commit_for_moderation(
        self,
        package_name: str,
        version_id: int,
        priority_update: int = 0
    ) -> Dict[str, Any]:
        """
        Submit version draft for moderation.

        Official API endpoint:
        POST /public/v1/application/{packageName}/version/{versionId}/commit?priorityUpdate={priorityUpdate}

        Args:
            package_name: Package name
            version_id: Version ID
            priority_update: Priority (0-5, default 0)

        Returns:
            Dict with commit result
        """
        try:
            logger.info(f"[RUSTORE-CLIENT] Committing version {version_id} for moderation")

            params = {
                "priorityUpdate": str(priority_update)
            }

            result = await self._make_request(
                "POST",
                f"/application/{package_name}/version/{version_id}/commit",
                params=params
            )

            if result.get("success"):
                logger.info(f"[RUSTORE-CLIENT] Version committed for moderation successfully")
            else:
                logger.error(f"[RUSTORE-CLIENT] Failed to commit: {result}")

            return result

        except Exception as e:
            logger.error(f"[RUSTORE-CLIENT] Commit failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "COMMIT_ERROR",
                    "message": "Failed to commit version for moderation",
                    "details": str(e)
                }
            }

    async def get_version_status(
        self,
        package_name: str,
        version_id: Optional[int] = None,
        version_statuses: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get version status information.

        Official API endpoint:
        GET /public/v1/application/{packageName}/version?ids={versionId}&versionStatuses={statuses}

        Args:
            package_name: Package name
            version_id: Specific version ID (optional)
            version_statuses: Comma-separated status filter (optional)

        Returns:
            Dict with version information
        """
        try:
            params = {}

            if version_id:
                params["ids"] = str(version_id)

            if version_statuses:
                params["versionStatuses"] = version_statuses

            logger.debug(f"[RUSTORE-CLIENT] Getting version status with params: {params}")

            result = await self._make_request(
                "GET",
                f"/application/{package_name}/version",
                params=params
            )

            if result.get("success"):
                data = result.get("data", {})
                content = data.get("content", [])
                logger.info(f"[RUSTORE-CLIENT] Retrieved {len(content)} version(s)")

                # If we queried for specific version, return its status
                if version_id and content:
                    version_data = content[0]
                    status = version_data.get("versionStatus", "unknown")
                    logger.info(f"[RUSTORE-CLIENT] Version {version_id} status: {status}")

                    return {
                        "success": True,
                        "versionId": version_id,
                        "status": status,
                        "data": version_data
                    }

            return result

        except Exception as e:
            logger.error(f"[RUSTORE-CLIENT] Get status failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "STATUS_ERROR",
                    "message": "Failed to get version status",
                    "details": str(e)
                }
            }

    async def check_and_delete_existing_draft(self, package_name: str) -> Dict[str, Any]:
        """
        Check for existing draft versions and delete them.

        RuStore allows only one draft per app.

        Args:
            package_name: Package name

        Returns:
            Dict with operation result
        """
        try:
            logger.info("[RUSTORE-CLIENT] Checking for existing drafts...")

            # Get versions with DRAFT status
            result = await self.get_version_status(
                package_name=package_name,
                version_statuses="DRAFT"
            )

            if result.get("success"):
                data = result.get("data", {})
                content = data.get("content", [])

                if content:
                    # Found existing drafts - delete them
                    for draft in content:
                        draft_id = draft.get("versionId")
                        draft_name = draft.get("versionName", "unknown")
                        logger.info(f"[RUSTORE-CLIENT] Found existing draft: {draft_id} ({draft_name})")

                        # Delete the draft
                        delete_result = await self._make_request(
                            "DELETE",
                            f"/application/{package_name}/version/{draft_id}"
                        )

                        if delete_result.get("success"):
                            logger.info(f"[RUSTORE-CLIENT] ✅ Deleted existing draft {draft_id}")
                        else:
                            logger.warning(f"[RUSTORE-CLIENT] ⚠️  Failed to delete draft {draft_id}")
                            # Continue anyway - RuStore might allow overwrite

            return {"success": True}

        except Exception as e:
            logger.error(f"[RUSTORE-CLIENT] Error checking drafts: {str(e)}", exc_info=True)
            # Don't fail - continue with draft creation attempt
            return {"success": True, "warning": "Could not check for existing drafts"}

    async def upload_apk(
        self,
        apk_path: str,
        version_name: str,
        version_code: int,
        track: str,
        changelog: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Complete APK upload workflow to RuStore.

        Multi-step process:
        1. Acquire upload lock (prevent concurrent uploads)
        2. Check and delete existing drafts
        3. Create version draft
        4. Upload APK file
        5. Commit for moderation

        Args:
            apk_path: Path to APK file
            version_name: Version name (for reference)
            version_code: Version code
            track: Distribution track (not used in current implementation)
            changelog: Changelog text (optional)

        Returns:
            Dict with upload result
        """
        # Check if another upload is in progress
        if self._current_status["active"]:
            logger.warning(f"⚠️ [UPLOAD] Another upload is already in progress")
            logger.warning(f"⚠️ [UPLOAD] Current stage: {self._current_status['stage']}")
            logger.warning(f"⚠️ [UPLOAD] Progress: {self._current_status['progress']}%")
            return {
                "success": False,
                "error": {
                    "code": "UPLOAD_IN_PROGRESS",
                    "message": "Another upload is currently in progress",
                    "details": f"Current stage: {self._current_status['stage']} ({self._current_status['progress']}%)",
                    "suggestion": "Wait for the current upload to complete or check the status"
                }
            }

        # Acquire upload lock
        if not await self._acquire_upload_lock():
            return {
                "success": False,
                "error": {
                    "code": "LOCK_TIMEOUT",
                    "message": "Could not acquire upload lock",
                    "details": "Timeout waiting for another upload to complete",
                    "suggestion": "Wait a few minutes and try again"
                }
            }

        try:
            apk_file = Path(apk_path)
            if not apk_file.exists():
                self._release_upload_lock()
                return {
                    "success": False,
                    "error": {
                        "code": "FILE_NOT_FOUND",
                        "message": "APK file not found",
                        "details": str(apk_path)
                    }
                }

            package_name = self.app_id
            self._update_status("validating", 5, f"Validating APK: {apk_file.name}")

            # Step 0: Check and delete existing drafts
            logger.info(f"=== Step 0: Checking for existing drafts ===")
            self._update_status("checking_drafts", 10, "Checking for existing drafts...")
            await self.check_and_delete_existing_draft(package_name)

            # Step 1: Create version draft
            logger.info(f"=== Step 1: Creating draft for version {version_name} ({version_code}) ===")
            self._update_status("creating_draft", 20, f"Creating draft for version {version_name}")

            draft_result = await self.create_version_draft(
                package_name=package_name,
                version_name=version_name,
                version_code=version_code,
                whats_new=changelog
            )

            if not draft_result.get("success"):
                logger.error(f"Failed to create draft: {draft_result}")
                self._release_upload_lock()
                return draft_result

            version_id = draft_result.get("versionId")
            if not version_id:
                self._release_upload_lock()
                return {
                    "success": False,
                    "error": {
                        "code": "NO_VERSION_ID",
                        "message": "No versionId in draft response",
                        "details": draft_result
                    }
                }

            logger.info(f"Draft created with versionId: {version_id}")
            self._update_status("draft_created", 40, f"Draft created (ID: {version_id})")

            # Step 2: Upload APK file
            logger.info(f"=== Step 2: Uploading APK file ===")
            self._update_status("uploading_apk", 50, f"Uploading APK file ({apk_file.stat().st_size / 1024 / 1024:.2f} MB)...")

            upload_result = await self.upload_apk_file(
                package_name=package_name,
                version_id=version_id,
                apk_path=apk_path,
                is_main_apk=True,
                services_type="Unknown"
            )

            if not upload_result.get("success"):
                logger.error(f"Failed to upload APK: {upload_result}")
                self._release_upload_lock()
                return {
                    "success": False,
                    "error": upload_result.get("error"),
                    "versionId": version_id,
                    "stage": "upload_failed"
                }

            self._update_status("apk_uploaded", 80, "APK file uploaded successfully")

            # Step 3: Commit for moderation
            logger.info(f"=== Step 3: Committing for moderation ===")
            self._update_status("committing", 90, "Submitting for moderation...")

            commit_result = await self.commit_for_moderation(
                package_name=package_name,
                version_id=version_id,
                priority_update=0
            )

            if not commit_result.get("success"):
                logger.warning(f"Failed to commit for moderation: {commit_result}")
                # Don't fail here - APK is uploaded, just needs manual commit
                self._release_upload_lock()
                return {
                    "success": True,
                    "versionId": version_id,
                    "status": "uploaded_pending_commit",
                    "rustoreUrl": f"https://console.rustore.ru/apps/{package_name}/versions/{version_id}",
                    "message": "APK uploaded successfully but not committed. Please commit manually in console.",
                    "apiResponse": {
                        "draft": draft_result,
                        "upload": upload_result,
                        "commit": commit_result
                    }
                }

            logger.info(f"=== Upload complete! Version ID: {version_id} ===")
            self._update_status("completed", 100, f"✅ Upload complete! Version ID: {version_id}")

            result = {
                "success": True,
                "versionId": version_id,
                "status": "submitted_for_moderation",
                "rustoreUrl": f"https://console.rustore.ru/apps/{package_name}/versions/{version_id}",
                "message": "APK uploaded and submitted for moderation successfully!",
                "apiResponse": {
                    "draft": draft_result,
                    "upload": upload_result,
                    "commit": commit_result
                }
            }

            self._release_upload_lock()
            return result

        except Exception as e:
            logger.error(f"Upload failed: {str(e)}", exc_info=True)
            self._release_upload_lock()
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
            package_name = self.app_id

            result = await self.get_version_status(
                package_name=package_name,
                version_id=int(upload_id)
            )

            if result.get("success"):
                status = result.get("status", "unknown")
                version_data = result.get("data", {})

                # Map RuStore statuses to progress
                progress_map = {
                    "DRAFT": 10,
                    "AUTO_CHECK": 20,
                    "TAKEN_FOR_MODERATION": 40,
                    "MODERATION": 50,
                    "READY_FOR_PUBLICATION": 80,
                    "ACTIVE": 100,
                    "PUBLISHED": 100,
                    "PARTIAL_ACTIVE": 90
                }

                return {
                    "status": status,
                    "progress": progress_map.get(status, 50),
                    "stage": status,
                    "versionId": upload_id,
                    "data": version_data
                }
            else:
                return {
                    "status": "error",
                    "progress": 0,
                    "stage": "Error",
                    "versionId": upload_id
                }

        except ValueError:
            # Invalid version ID format
            logger.error(f"Invalid version ID format: {upload_id}")
            return {
                "status": "error",
                "progress": 0,
                "stage": "Error",
                "versionId": upload_id
            }
        except Exception as e:
            logger.error(f"Failed to get status: {str(e)}")
            return {
                "status": "error",
                "progress": 0,
                "stage": "Error",
                "versionId": upload_id
            }

    async def upload_aab_signature(
        self,
        signature_zip_path: str,
        certificate_pem_path: str,
        package_name: str,
        version_id: str
    ) -> Dict[str, Any]:
        """
        Upload AAB signature files before AAB upload.

        Note: AAB upload endpoints may differ from APK. Check official docs.

        Args:
            signature_zip_path: Path to signature ZIP file
            certificate_pem_path: Path to certificate PEM file
            package_name: Package name
            version_id: Version ID from draft creation

        Returns:
            Dict with upload result
        """
        try:
            sig_zip_file = Path(signature_zip_path)
            pem_file = Path(certificate_pem_path)

            if not sig_zip_file.exists():
                return {
                    "success": False,
                    "error": {
                        "code": "FILE_NOT_FOUND",
                        "message": "Signature ZIP file not found",
                        "details": str(signature_zip_path)
                    }
                }

            if not pem_file.exists():
                return {
                    "success": False,
                    "error": {
                        "code": "FILE_NOT_FOUND",
                        "message": "Certificate PEM file not found",
                        "details": str(certificate_pem_path)
                    }
                }

            # Note: These endpoints may not be official - check RuStore documentation
            logger.warning("[RUSTORE-CLIENT] AAB signature upload endpoints - verify with official docs")

            from aiohttp import FormData

            # Upload signature ZIP
            with open(signature_zip_path, "rb") as f:
                zip_data = f.read()

            zip_file_obj = io.BytesIO(zip_data)
            zip_form = FormData()
            zip_form.add_field('file', zip_file_obj, filename=sig_zip_file.name)

            zip_result = await self._make_request(
                "POST",
                f"/application/{package_name}/version/{version_id}/uploadPrivateKey",
                files=zip_form
            )

            if not zip_result.get("success"):
                return zip_result

            # Upload certificate PEM
            with open(certificate_pem_path, "rb") as f:
                pem_data = f.read()

            pem_file_obj = io.BytesIO(pem_data)
            pem_form = FormData()
            pem_form.add_field('file', pem_file_obj, filename=pem_file.name)

            pem_result = await self._make_request(
                "POST",
                f"/application/{package_name}/version/{version_id}/uploadCertificate",
                files=pem_form
            )

            if not pem_result.get("success"):
                return pem_result

            return {
                "success": True,
                "message": "Signature files uploaded successfully",
                "apiResponse": {
                    "zip": zip_result,
                    "pem": pem_result
                }
            }

        except Exception as e:
            logger.error(f"Signature upload failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "SIGNATURE_UPLOAD_ERROR",
                    "message": "Failed to upload signature files",
                    "details": str(e)
                }
            }

    async def upload_aab(
        self,
        aab_path: str,
        version_name: str,
        version_code: int,
        track: str,
        signature_zip_path: str,
        certificate_pem_path: str,
        changelog: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload AAB to RuStore.

        Note: AAB upload workflow may differ. Check official RuStore documentation.

        Multi-step process:
        1. Create version draft
        2. Upload signature files (ZIP + PEM)
        3. Upload AAB file
        4. Commit for moderation

        Args:
            aab_path: Path to AAB file
            version_name: Version name
            version_code: Version code
            track: Distribution track
            signature_zip_path: Path to signature ZIP file
            certificate_pem_path: Path to certificate PEM file
            changelog: Changelog text

        Returns:
            Dict with upload result
        """
        try:
            aab_file = Path(aab_path)
            if not aab_file.exists():
                return {
                    "success": False,
                    "error": {
                        "code": "FILE_NOT_FOUND",
                        "message": "AAB file not found",
                        "details": str(aab_path)
                    }
                }

            package_name = self.app_id

            # Step 0: Check and delete existing drafts
            logger.info(f"Checking for existing drafts before AAB upload...")
            await self.check_and_delete_existing_draft(package_name)

            # Step 1: Create version draft
            logger.info(f"Creating draft for AAB version {version_name} ({version_code})")

            draft_result = await self.create_version_draft(
                package_name=package_name,
                version_name=version_name,
                version_code=version_code,
                whats_new=changelog
            )

            if not draft_result.get("success"):
                return draft_result

            version_id = draft_result.get("versionId")
            if not version_id:
                return {
                    "success": False,
                    "error": {
                        "code": "NO_VERSION_ID",
                        "message": "No versionId in draft response",
                        "details": draft_result
                    }
                }

            # Step 2: Upload signature files
            logger.info("Uploading signature files...")

            sig_result = await self.upload_aab_signature(
                signature_zip_path=signature_zip_path,
                certificate_pem_path=certificate_pem_path,
                package_name=package_name,
                version_id=version_id
            )

            if not sig_result.get("success"):
                return sig_result

            # Step 3: Upload AAB file (endpoint may differ - verify with docs)
            logger.info(f"Uploading AAB file: {aab_file.name}")

            with open(aab_path, "rb") as f:
                aab_data = f.read()

            aab_file_obj = io.BytesIO(aab_data)

            from aiohttp import FormData
            aab_form = FormData()
            aab_form.add_field('file', aab_file_obj, filename=aab_file.name)

            upload_result = await self._make_request(
                "POST",
                f"/application/{package_name}/version/{version_id}/aab",  # Verify this endpoint
                files=aab_form
            )

            if not upload_result.get("success"):
                return {
                    "success": False,
                    "error": upload_result.get("error"),
                    "versionId": version_id,
                    "stage": "upload_failed"
                }

            # Step 4: Commit for moderation
            commit_result = await self.commit_for_moderation(
                package_name=package_name,
                version_id=version_id
            )

            if not commit_result.get("success"):
                return {
                    "success": True,
                    "versionId": version_id,
                    "status": "uploaded_pending_commit",
                    "rustoreUrl": f"https://console.rustore.ru/apps/{package_name}/versions/{version_id}",
                    "message": "AAB uploaded but not committed",
                    "apiResponse": {
                        "draft": draft_result,
                        "signature": sig_result,
                        "upload": upload_result,
                        "commit": commit_result
                    }
                }

            return {
                "success": True,
                "versionId": version_id,
                "status": "submitted_for_moderation",
                "rustoreUrl": f"https://console.rustore.ru/apps/{package_name}/versions/{version_id}",
                "message": "AAB uploaded successfully!",
                "apiResponse": {
                    "draft": draft_result,
                    "signature": sig_result,
                    "upload": upload_result,
                    "commit": commit_result
                }
            }

        except Exception as e:
            logger.error(f"AAB upload failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "UPLOAD_ERROR",
                    "message": "Failed to upload AAB",
                    "details": str(e)
                }
            }


# Singleton instance
rustore_client = RuStoreClient()


class RuStoreClientCustom(RuStoreClient):
    """Custom RuStore client for testing with specific credentials."""

    def __init__(self, auth, app_id: str, base_url: str):
        """
        Initialize with custom auth and config.

        Args:
            auth: RuStoreAuth instance with test credentials
            app_id: Application ID (package name)
            base_url: Base API URL
        """
        self.auth = auth
        self.app_id = app_id
        self.base_url = base_url
