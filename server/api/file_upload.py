"""
File upload API for uploading APK/AAB files to server.
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import tempfile
import os

from utils.logger import logger

router = APIRouter(prefix="/file", tags=["File Upload"])


@router.post("/upload")
async def upload_package_file(file: UploadFile = File(...)):
    """
    Upload APK or AAB file to server temp directory.

    Returns the path to the uploaded file for subsequent processing.

    Returns:
        JSON with filePath and file details
    """
    temp_file = None
    temp_path = None

    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")

        filename = file.filename
        ext = Path(filename).suffix.lower()

        if ext not in ['.apk', '.aab']:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type: {ext}. Only .apk and .aab are supported"
            )

        logger.info(f"[FILE-UPLOAD] Uploading file: {filename} ({file.size} bytes)")

        # Create temp file with original filename
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as temp_file:
            temp_path = temp_file.name

            # Write uploaded content
            content = await file.read()
            temp_file.write(content)
            temp_file.flush()

        # Get file size
        file_size = Path(temp_path).stat().st_size

        logger.info(f"[FILE-UPLOAD] ✅ File uploaded to: {temp_path}")
        logger.info(f"[FILE-UPLOAD] File size: {file_size} bytes ({file_size / 1024 / 1024:.2f} MB)")

        return {
            "success": True,
            "filePath": temp_path,
            "filename": filename,
            "fileSize": file_size,
            "fileType": ext[1:]  # 'apk' or 'aab' without dot
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[FILE-UPLOAD] Error uploading file: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")

    except Exception as e:
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
                logger.debug(f"[FILE-UPLOAD] Cleaned up temp file: {temp_path}")
            except:
                pass


@router.delete("/cleanup")
async def cleanup_temp_file(filePath: str):
    """
    Delete a temporary file after processing.

    Args:
        filePath: Path to the temporary file to delete

    Returns:
        Success/failure status
    """
    try:
        if not filePath:
            return {"success": False, "message": "No filePath provided"}

        path = Path(filePath)

        if not path.exists():
            return {"success": True, "message": "File not found (already deleted)"}

        os.unlink(filePath)
        logger.info(f"[FILE-UPLOAD] Cleaned up temp file: {filePath}")

        return {"success": True, "message": "File deleted successfully"}

    except Exception as e:
        logger.error(f"[FILE-UPLOAD] Error deleting file {filePath}: {str(e)}", exc_info=True)
        return {
            "success": False,
            "message": f"Failed to delete file: {str(e)}"
        }
