from fastapi import APIRouter, UploadFile, File, Query
from typing import Optional

from services import apk_service
from models.apk import ApkValidationResponse, VersionCheckResponse
from utils.logger import logger

router = APIRouter(prefix="/apk", tags=["APK"])


@router.post("/validate", response_model=ApkValidationResponse)
async def validate_apk(file: UploadFile = File(...)):
    """
    Validate APK file and extract metadata.

    Uploads an APK file and validates it:
    - Checks file format
    - Extracts versionName and versionCode
    - Validates signature
    - Checks size limits
    """
    # Save uploaded file temporarily
    import tempfile
    import os

    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, file.filename or "upload.apk")

    try:
        # Write uploaded file
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        logger.info(f"Validating APK: {file.filename}")

        # Validate
        result = await apk_service.validate_apk(temp_path)

        return result

    finally:
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        os.rmdir(temp_dir)


@router.get("/check-version", response_model=VersionCheckResponse)
async def check_version_conflict(
    versionCode: int = Query(..., description="Version code to check"),
    packageName: str = Query(..., description="Package name")
):
    """
    Check if versionCode conflicts with previous uploads.

    Returns information about:
    - Whether there's a conflict
    - Suggested version code if conflict exists
    - List of previous uploads with the same version
    """
    logger.info(f"Checking version conflict: {packageName} v{versionCode}")

    result = await apk_service.check_version_conflict(versionCode, packageName)

    return result
