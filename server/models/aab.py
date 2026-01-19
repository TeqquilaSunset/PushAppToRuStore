"""
AAB (Android App Bundle) data models for validation and upload.
"""
from pydantic import BaseModel
from typing import Optional, List


class AabMetadata(BaseModel):
    """Metadata extracted from AAB file."""
    packageName: str
    versionName: str
    versionCode: int
    minSdkVersion: Optional[int] = None
    targetSdkVersion: Optional[int] = None


class AabValidationError(BaseModel):
    """Validation error for AAB file."""
    code: str
    message: str
    details: Optional[str] = None
    suggestion: Optional[str] = None


class AabValidationResponse(BaseModel):
    """Response from AAB validation."""
    valid: bool
    metadata: Optional[AabMetadata] = None
    warnings: List[str] = []
    errors: List[AabValidationError] = []
    requiresSignature: bool = True  # AAB requires signature files (ZIP + PEM)
