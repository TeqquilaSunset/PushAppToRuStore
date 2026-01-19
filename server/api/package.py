"""
Unified package validation API for both APK and AAB files.
Auto-detects file type by extension and routes to appropriate service.
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import tempfile
import os

from services import apk_service, aab_service
from models.apk import ApkValidationResponse, ValidationError as APKValidationError
from models.aab import AabValidationResponse, AabValidationError
from utils.logger import logger

router = APIRouter(prefix="/package", tags=["Package Validation"])


@router.post("/validate")
async def validate_package(file: UploadFile = File(...)):
    """
    Validate package file (APK or AAB).

    Auto-detects file type by extension and routes to appropriate validation service.

    Returns:
        Unified response with validation results
    """
    # Create temp file for validation
    temp_file = None
    temp_path = None

    try:
        # Check file extension
        filename = file.filename or ""
        ext = Path(filename).suffix.lower()

        if ext not in ['.apk', '.aab']:
            return {
                "valid": False,
                "fileType": "unknown",
                "errors": [{
                    "code": "UNSUPPORTED_FILE_TYPE",
                    "message": f"Unsupported file type: {ext}",
                    "details": "Only .apk and .aab files are supported",
                    "suggestion": "Please upload an APK or AAB file"
                }]
            }

        # Create temp file
        suffix = ext
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_path = temp_file.name
            # Write uploaded content
            content = await file.read()
            temp_file.write(content)
            temp_file.flush()

        # Route to appropriate service
        if ext == '.apk':
            logger.info(f"Validating APK file: {filename}")
            apk_result: ApkValidationResponse = await apk_service.validate_apk(temp_path)

            # Convert to unified response format
            return {
                "valid": apk_result.valid,
                "fileType": "apk",
                "metadata": apk_result.metadata.dict() if apk_result.metadata else None,
                "warnings": apk_result.warnings,
                "errors": [err.dict() for err in apk_result.errors],
                "requiresSignature": False  # APK doesn't require separate signature files
            }

        elif ext == '.aab':
            logger.info(f"Validating AAB file: {filename}")
            aab_result: AabValidationResponse = await aab_service.validate_aab(temp_path)

            # Convert to unified response format
            return {
                "valid": aab_result.valid,
                "fileType": "aab",
                "metadata": aab_result.metadata.dict() if aab_result.metadata else None,
                "warnings": aab_result.warnings,
                "errors": [err.dict() for err in aab_result.errors],
                "requiresSignature": aab_result.requiresSignature
            }

    except Exception as e:
        logger.error(f"Error validating package: {str(e)}", exc_info=True)
        return {
            "valid": False,
            "fileType": "unknown",
            "errors": [{
                "code": "VALIDATION_ERROR",
                "message": "Failed to validate package",
                "details": str(e)
            }]
        }

    finally:
        # Clean up temp file
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except Exception as e:
                logger.warning(f"Failed to delete temp file {temp_path}: {str(e)}")
