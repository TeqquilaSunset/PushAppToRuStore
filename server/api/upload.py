from fastapi import APIRouter, HTTPException, BackgroundTasks
from pathlib import Path
from datetime import datetime

from services import rustore_client, history_service, apk_service, aab_service, llm_service
from models.upload import UploadRequest, UploadResponse, UploadStatusResponse
from utils.logger import logger
from utils.config import config

router = APIRouter(prefix="/upload", tags=["Upload"])


@router.post("/", response_model=UploadResponse)
async def upload_to_rustore(request: UploadRequest, background_tasks: BackgroundTasks):
    """
    Upload APK or AAB to RuStore with metadata.

    Validates the package, uploads to RuStore, and saves to history.
    Supports both APK and AAB file types.
    """
    try:
        file_type = request.fileType or 'apk'
        logger.info(f"Uploading {file_type.upper()}: {request.versionName} ({request.versionCode})")

        # Validate package file exists
        package_path = Path(request.packagePath)
        if not package_path.exists():
            return UploadResponse(
                success=False,
                error={
                    "code": "FILE_NOT_FOUND",
                    "message": f"{file_type.upper()} file not found",
                    "details": f"File not found: {request.packagePath}",
                    "suggestion": "Check that the package file path is correct"
                }
            )

        # Route based on file type
        if file_type == 'apk':
            return await _upload_apk(request, package_path)
        elif file_type == 'aab':
            return await _upload_aab(request, package_path)
        else:
            return UploadResponse(
                success=False,
                error={
                    "code": "UNSUPPORTED_FILE_TYPE",
                    "message": f"Unsupported file type: {file_type}",
                    "details": "Only 'apk' and 'aab' are supported",
                    "suggestion": "Use 'apk' or 'aab' as fileType"
                }
            )

    except Exception as e:
        logger.error(f"Error during upload: {str(e)}", exc_info=True)
        return UploadResponse(
            success=False,
            error={
                "code": "UPLOAD_ERROR",
                "message": "Failed to upload package",
                "details": str(e)
            }
        )


async def _upload_apk(request: UploadRequest, package_path: Path) -> UploadResponse:
    """Upload APK to RuStore."""
    try:
        # Check version code against existing versions
        package_name = config.RUSTORE_APP_ID
        logger.info(f"[UPLOAD] Checking version code for package: {package_name}")

        version_check = await rustore_client.get_version_status(
            package_name=package_name
        )

        if version_check.get("success"):
            data = version_check.get("data", {})
            versions = data.get("content", [])

            if versions:
                # Find the maximum version code
                max_version_code = max(v.get("versionCode", 0) for v in versions)
                logger.info(f"[UPLOAD] Current max version code in RuStore: {max_version_code}")
                logger.info(f"[UPLOAD] Uploading version code: {request.versionCode}")

                if request.versionCode <= max_version_code:
                    return UploadResponse(
                        success=False,
                        error={
                            "code": "VERSION_CODE_CONFLICT",
                            "message": f"Version code must be greater than existing version",
                            "details": f"Current max version code: {max_version_code}, uploading: {request.versionCode}",
                            "suggestion": f"Rebuild APK with versionCode > {max_version_code} (e.g., {max_version_code + 1})",
                            "currentVersions": [
                                {
                                    "versionName": v.get("versionName"),
                                    "versionCode": v.get("versionCode"),
                                    "status": v.get("versionStatus")
                                }
                                for v in versions[:5]  # Show last 5 versions
                            ]
                        }
                    )

        # Get APK metadata for history
        validation = await apk_service.validate_apk(request.packagePath)
        if not validation.valid:
            return UploadResponse(
                success=False,
                error={
                    "code": "INVALID_APK",
                    "message": "APK validation failed",
                    "details": "; ".join([e.message for e in validation.errors]),
                    "suggestion": "Fix the validation errors and try again"
                }
            )

        apk_file_info = {
            "name": package_path.name,
            "path": str(package_path.absolute()),
            "sizeBytes": package_path.stat().st_size
        }

        version_info = {
            "name": request.versionName,
            "code": request.versionCode
        }

        # Upload to RuStore
        result = await rustore_client.upload_apk(
            apk_path=request.packagePath,
            version_name=request.versionName,
            version_code=request.versionCode,
            track=request.track,
            changelog=request.changelog
        )

        # Check for specific version code error from RuStore
        if not result.get("success"):
            error = result.get("error", {})
            error_details = error.get("details", "")

            if "Version Code" in error_details or "versionCode" in error_details.lower():
                # Get current versions again to show user
                version_check = await rustore_client.get_version_status(
                    package_name=package_name
                )

                current_versions = []
                if version_check.get("success"):
                    data = version_check.get("data", {})
                    versions = data.get("content", [])
                    max_version_code = max(v.get("versionCode", 0) for v in versions) if versions else 0

                    current_versions = [
                        {
                            "versionName": v.get("versionName"),
                            "versionCode": v.get("versionCode"),
                            "status": v.get("versionStatus")
                        }
                        for v in versions[:5]
                    ]

                    # Enhance error message
                    result["error"] = {
                        "code": "VERSION_CODE_TOO_LOW",
                        "message": "RuStore rejected upload: Version code must be greater than existing version",
                        "details": error_details,
                        "suggestion": f"Rebuild APK with versionCode > {max_version_code} (e.g., {max_version_code + 1})",
                        "currentVersions": current_versions
                    }

        return await _finalize_upload(request, apk_file_info, version_info, result)

    except Exception as e:
        logger.error(f"Error uploading APK: {str(e)}", exc_info=True)
        return UploadResponse(
            success=False,
            error={
                "code": "APK_UPLOAD_ERROR",
                "message": "Failed to upload APK",
                "details": str(e)
            }
        )


async def _upload_aab(request: UploadRequest, package_path: Path) -> UploadResponse:
    """Upload AAB to RuStore."""
    try:
        # Check version code against existing versions (same as APK)
        package_name = config.RUSTORE_APP_ID
        logger.info(f"[UPLOAD] Checking version code for package: {package_name}")

        version_check = await rustore_client.get_version_status(
            package_name=package_name
        )

        if version_check.get("success"):
            data = version_check.get("data", {})
            versions = data.get("content", [])

            if versions:
                max_version_code = max(v.get("versionCode", 0) for v in versions)
                logger.info(f"[UPLOAD] Current max version code in RuStore: {max_version_code}")
                logger.info(f"[UPLOAD] Uploading version code: {request.versionCode}")

                if request.versionCode <= max_version_code:
                    return UploadResponse(
                        success=False,
                        error={
                            "code": "VERSION_CODE_CONFLICT",
                            "message": f"Version code must be greater than existing version",
                            "details": f"Current max version code: {max_version_code}, uploading: {request.versionCode}",
                            "suggestion": f"Rebuild AAB with versionCode > {max_version_code} (e.g., {max_version_code + 1})",
                            "currentVersions": [
                                {
                                    "versionName": v.get("versionName"),
                                    "versionCode": v.get("versionCode"),
                                    "status": v.get("versionStatus")
                                }
                                for v in versions[:5]
                            ]
                        }
                    )

        # Validate AAB signature files are provided
        if not request.signatureZipPath or not request.signaturePemPath:
            return UploadResponse(
                success=False,
                error={
                    "code": "MISSING_SIGNATURE_FILES",
                    "message": "AAB upload requires signature files",
                    "details": "Both signatureZipPath and signaturePemPath must be provided",
                    "suggestion": "Generate signature files using PEPK tool and provide their paths"
                }
            )

        # Validate signature files exist
        sig_zip_path = Path(request.signatureZipPath)
        sig_pem_path = Path(request.signaturePemPath)

        if not sig_zip_path.exists():
            return UploadResponse(
                success=False,
                error={
                    "code": "FILE_NOT_FOUND",
                    "message": "Signature ZIP file not found",
                    "details": f"File not found: {request.signatureZipPath}",
                    "suggestion": "Check that the signature ZIP path is correct"
                }
            )

        if not sig_pem_path.exists():
            return UploadResponse(
                success=False,
                error={
                    "code": "FILE_NOT_FOUND",
                    "message": "Certificate PEM file not found",
                    "details": f"File not found: {request.signaturePemPath}",
                    "suggestion": "Check that the certificate PEM path is correct"
                }
            )

        # Get AAB metadata for history
        validation = await aab_service.validate_aab(request.packagePath)
        if not validation.valid:
            return UploadResponse(
                success=False,
                error={
                    "code": "INVALID_AAB",
                    "message": "AAB validation failed",
                    "details": "; ".join([e.message for e in validation.errors]),
                    "suggestion": "Fix the validation errors and try again"
                }
            )

        aab_file_info = {
            "name": package_path.name,
            "path": str(package_path.absolute()),
            "sizeBytes": package_path.stat().st_size
        }

        version_info = {
            "name": request.versionName,
            "code": request.versionCode
        }

        # Upload AAB to RuStore
        result = await rustore_client.upload_aab(
            aab_path=request.packagePath,
            version_name=request.versionName,
            version_code=request.versionCode,
            track=request.track,
            signature_zip_path=request.signatureZipPath,
            certificate_pem_path=request.signaturePemPath,
            changelog=request.changelog
        )

        return await _finalize_upload(request, aab_file_info, version_info, result)

    except Exception as e:
        logger.error(f"Error uploading AAB: {str(e)}", exc_info=True)
        return UploadResponse(
            success=False,
            error={
                "code": "AAB_UPLOAD_ERROR",
                "message": "Failed to upload AAB",
                "details": str(e)
            }
        )


async def _finalize_upload(
    request: UploadRequest,
    file_info: dict,
    version_info: dict,
    result: dict
) -> UploadResponse:
    """Finalize upload by saving to history and returning response."""
    # Get git info if available
    git_info = await _get_git_info(request.packagePath)

    # Save to history
    upload_id = await history_service.add_upload(
        apk_file=file_info,
        version=version_info,
        track=request.track,
        changelog=request.changelog,
        notes=request.notes,
        rustore_url=result.get("rustoreUrl") if result.get("success") else None,
        api_response=result.get("apiResponse"),
        error=result.get("error"),
        git_info=git_info
    )

    if result.get("success"):
        logger.info(f"Upload successful: {upload_id}")
        return UploadResponse(
            success=True,
            uploadId=upload_id,
            rustoreUrl=result.get("rustoreUrl"),
            status=result.get("status"),
            message=f"{request.fileType.upper()} uploaded successfully"
        )
    else:
        logger.error(f"Upload failed: {result.get('error')}")
        return UploadResponse(
            success=False,
            error=result.get("error")
        )


@router.get("/status/{upload_id}", response_model=UploadStatusResponse)
async def get_upload_status(upload_id: str):
    """
    Get upload status from RuStore.

    Returns the current status of an upload operation.
    """
    try:
        logger.info(f"Checking upload status: {upload_id}")

        # Get upload from history
        upload = await history_service.get_upload_details(upload_id)

        if not upload:
            raise HTTPException(status_code=404, detail="Upload not found")

        # If upload is in history, return its status
        return UploadStatusResponse(
            uploadId=upload_id,
            status=upload.status,
            progress=100 if upload.status == "success" else 0,
            stage="Completed" if upload.status == "success" else "Error",
            startedAt=upload.timestamp.isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting upload status: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get upload status")


async def _get_git_info(apk_path: str) -> dict:
    """Get git repository information."""
    try:
        import subprocess
        apk_file = Path(apk_path)
        repo_path = _find_git_repo(apk_file)

        if not repo_path:
            return {}

        # Get commit hash
        commit = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL
        ).decode().strip()

        # Get branch
        branch = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "--abbrev-ref", "HEAD"],
            stderr=subprocess.DEVNULL
        ).decode().strip()

        # Get latest tag
        try:
            tag = subprocess.check_output(
                ["git", "-C", str(repo_path), "describe", "--tags", "--abbrev=0"],
                stderr=subprocess.DEVNULL
            ).decode().strip()
        except:
            tag = None

        return {
            "commit": commit,
            "branch": branch,
            "tag": tag
        }

    except Exception as e:
        logger.warning(f"Error getting git info: {str(e)}")
        return {}


def _find_git_repo(path: Path):
    """Find git repository by searching upwards."""
    current = path.parent if path.is_file() else path

    while current != current.parent:
        git_dir = current / ".git"
        if git_dir.exists():
            return current
        current = current.parent

    return None


@router.delete("/draft/{version_id}")
async def delete_draft(version_id: int):
    """
    Delete a draft version from RuStore.

    Args:
        version_id: ID of the draft version to delete

    Returns:
        Success/error response
    """
    try:
        logger.info(f"[API] Deleting draft version {version_id}")

        package_name = config.RUSTORE_APP_ID
        if not package_name:
            return UploadResponse(
                success=False,
                error={
                    "code": "NO_APP_ID",
                    "message": "RuStore App ID not configured",
                    "details": "Please configure RUSTORE_APP_ID in settings",
                    "suggestion": "Go to Settings and configure RuStore credentials"
                }
            )

        result = await rustore_client._make_request(
            "DELETE",
            f"/application/{package_name}/version/{version_id}"
        )

        if result.get("success"):
            logger.info(f"[API] ✅ Draft {version_id} deleted successfully")
            return {
                "success": True,
                "message": f"Draft version {version_id} deleted successfully"
            }
        else:
            error = result.get("error", {})
            logger.error(f"[API] Failed to delete draft: {error}")
            return UploadResponse(
                success=False,
                error={
                    "code": error.get("code", "DELETE_FAILED"),
                    "message": error.get("message", "Failed to delete draft"),
                    "details": error.get("details", ""),
                    "suggestion": "Check version ID and try again"
                }
            )

    except Exception as e:
        logger.error(f"[API] Error deleting draft: {str(e)}", exc_info=True)
        return UploadResponse(
            success=False,
            error={
                "code": "DELETE_ERROR",
                "message": "Error deleting draft version",
                "details": str(e)
            }
        )


@router.get("/status")
async def get_upload_status():
    """
    Get current upload status.

    Returns information about active upload process if any.
    """
    try:
        status = rustore_client.get_current_status()
        logger.debug(f"[API] Upload status requested: {status}")
        return status

    except Exception as e:
        logger.error(f"[API] Error getting upload status: {str(e)}", exc_info=True)
        return {
            "active": False,
            "stage": "error",
            "progress": 0,
            "message": f"Error getting status: {str(e)}",
            "started_at": None
        }

