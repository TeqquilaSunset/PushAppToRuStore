import aiohttp
from pathlib import Path
from typing import Optional, Dict, Any

from utils.config import config
from utils.logger import logger


class RuStoreClient:
    """Client for RuStore Console API."""

    def __init__(self):
        self.base_url = config.RUSTORE_BASE_URL
        self.api_key = config.RUSTORE_API_KEY
        self.company_id = config.RUSTORE_COMPANY_ID
        self.app_id = config.RUSTORE_APP_ID

    async def upload_apk(
        self,
        apk_path: str,
        version_name: str,
        version_code: int,
        track: str,
        changelog: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload APK to RuStore.

        Args:
            apk_path: Path to APK file
            version_name: Version name (e.g., "1.0.0")
            version_code: Version code (integer)
            track: Distribution track (alpha, beta, production)
            changelog: Optional changelog text

        Returns:
            Dict with upload result
        """
        try:
            apk_file = Path(apk_path)
            if not apk_file.exists():
                raise FileNotFoundError(f"APK file not found: {apk_path}")

            # Prepare multipart form data
            data = aiohttp.FormData()
            data.add_field("file",
                          open(apk_path, "rb"),
                          filename=apk_file.name,
                          content_type="application/vnd.android.package-archive")
            data.add_field("track", track)
            data.add_field("versionName", version_name)
            data.add_field("versionCode", str(version_code))
            if changelog:
                data.add_field("changelog", changelog)

            # Make API request
            url = f"{self.base_url}/v1/applications/{self.app_id}/uploads"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "X-Company-ID": self.company_id
            }

            logger.info(f"Uploading APK to RuStore: {version_name} ({version_code})")

            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=data, headers=headers) as response:
                    response_text = await response.text()

                    if response.status == 200 or response.status == 201:
                        result = await response.json()
                        logger.info(f"APK uploaded successfully: {result.get('uploadId')}")
                        return {
                            "success": True,
                            "uploadId": result.get("uploadId"),
                            "rustoreUrl": result.get("consoleUrl"),
                            "status": result.get("status", "uploaded"),
                            "apiResponse": result
                        }
                    else:
                        logger.error(f"RuStore API error: {response.status} - {response_text}")
                        return self._handle_error(response.status, response_text)

        except FileNotFoundError as e:
            logger.error(f"APK file not found: {str(e)}")
            return {
                "success": False,
                "error": {
                    "code": "FILE_NOT_FOUND",
                    "message": "APK file not found",
                    "details": str(e),
                    "suggestion": "Check that the APK file path is correct"
                }
            }
        except Exception as e:
            logger.error(f"Error uploading APK: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": {
                    "code": "UPLOAD_ERROR",
                    "message": "Failed to upload APK to RuStore",
                    "details": str(e),
                    "suggestion": "Check your internet connection and API credentials"
                }
            }

    def _handle_error(self, status_code: int, response_text: str) -> Dict[str, Any]:
        """Handle RuStore API error responses."""
        error_map = {
            400: {
                "code": "BAD_REQUEST",
                "message": "Invalid request",
                "suggestion": "Check that all required fields are provided"
            },
            401: {
                "code": "UNAUTHORIZED",
                "message": "Authentication failed",
                "details": "Invalid or missing API key",
                "suggestion": "Check your RuStore API key in settings"
            },
            403: {
                "code": "FORBIDDEN",
                "message": "Access denied",
                "details": "Insufficient permissions",
                "suggestion": "Check that your API key has upload permissions"
            },
            409: {
                "code": "VERSION_CONFLICT",
                "message": "Version code already exists",
                "suggestion": "Try incrementing the version code"
            },
            413: {
                "code": "PAYLOAD_TOO_LARGE",
                "message": "APK file exceeds size limit",
                "suggestion": "Reduce APK size or contact RuStore support"
            },
            422: {
                "code": "UNPROCESSABLE_ENTITY",
                "message": "Validation error",
                "suggestion": "Check that metadata is valid"
            },
            429: {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many requests",
                "suggestion": "Wait a moment and try again"
            },
            500: {
                "code": "INTERNAL_ERROR",
                "message": "RuStore server error",
                "suggestion": "Try again later or contact RuStore support"
            }
        }

        error_info = error_map.get(
            status_code,
            {
                "code": "UNKNOWN_ERROR",
                "message": f"Unknown error (HTTP {status_code})",
                "details": response_text
            }
        )

        return {
            "success": False,
            "error": error_info
        }

    async def get_upload_status(self, upload_id: str) -> Dict[str, Any]:
        """
        Get upload status from RuStore.

        Args:
            upload_id: Upload ID from previous upload

        Returns:
            Dict with status information
        """
        try:
            url = f"{self.base_url}/v1/uploads/{upload_id}"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "X-Company-ID": self.company_id
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        result = await response.json()
                        return {
                            "status": result.get("status", "unknown"),
                            "progress": result.get("progress", 0),
                            "stage": result.get("stage", "")
                        }
                    else:
                        logger.error(f"Error checking upload status: {response.status}")
                        return {
                            "status": "error",
                            "progress": 0,
                            "stage": "Error"
                        }

        except Exception as e:
            logger.error(f"Error checking upload status: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "progress": 0,
                "stage": "Error"
            }

    async def test_connection(self) -> Dict[str, Any]:
        """
        Test connection to RuStore API.

        Returns:
            Dict with test result
        """
        try:
            # Try to get app info
            url = f"{self.base_url}/v1/applications/{self.app_id}"

            # Try multiple authorization header formats
            headers_variants = [
                {
                    "Authorization": f"Bearer {self.api_key}",
                    "X-Company-ID": self.company_id
                },
                {
                    "Authorization": self.api_key,
                    "X-Company-ID": self.company_id
                },
                {
                    "api-key": self.api_key,
                    "X-Company-ID": self.company_id
                }
            ]

            for headers in headers_variants:
                logger.info(f"Trying connection to: {url}")
                logger.debug(f"Headers: {headers}")

                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers) as response:
                        content_type = response.headers.get("Content-Type", "")
                        status = response.status

                        logger.info(f"Response status: {status}, Content-Type: {content_type}")

                        # Try to read response text for debugging
                        response_text = await response.text()
                        logger.debug(f"Response preview: {response_text[:200]}")

                        if status == 200 and "application/json" in content_type:
                            result = await response.json()
                            logger.info("RuStore API connection successful")
                            return {
                                "success": True,
                                "details": {
                                    "companyName": result.get("companyName", "Unknown"),
                                    "appName": result.get("name", "Unknown")
                                }
                            }

            # All variants failed
            return {
                "success": False,
                "message": "Authentication failed - tried multiple header formats",
                "details": {
                    "error": "All authorization formats failed",
                    "url": url,
                    "tip": "Check RuStore API documentation for correct format"
                }
            }

        except Exception as e:
            logger.error(f"RuStore API connection test failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "message": "Connection failed",
                "details": {"error": str(e), "tip": "Check API URL and credentials in .env file"}
            }


rustore_client = RuStoreClient()
