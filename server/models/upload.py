from pydantic import BaseModel
from typing import Optional, Literal


class UploadRequest(BaseModel):
    packagePath: str  # Path to APK or AAB file
    fileType: Literal['apk', 'aab'] = 'apk'  # File type
    versionName: str
    versionCode: int
    track: str  # alpha, beta, production
    changelog: Optional[str] = None
    notes: Optional[str] = None
    # AAB-specific fields
    signatureZipPath: Optional[str] = None  # Required for AAB
    signaturePemPath: Optional[str] = None  # Required for AAB


class UploadResponse(BaseModel):
    success: bool
    uploadId: Optional[str] = None
    rustoreUrl: Optional[str] = None
    status: Optional[str] = None
    message: Optional[str] = None
    error: Optional[dict] = None


class UploadStatusResponse(BaseModel):
    uploadId: str
    status: str  # pending, uploading, processing, completed, failed
    progress: int  # 0-100
    stage: str
    startedAt: str
    estimatedCompletion: Optional[str] = None
