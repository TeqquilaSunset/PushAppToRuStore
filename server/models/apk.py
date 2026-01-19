from pydantic import BaseModel
from typing import Optional, List, Dict


class SignatureInfo(BaseModel):
    valid: bool
    certificateFingerprint: Optional[str] = None
    signatureSchemes: Optional[Dict[str, bool]] = None  # v1, v2, v3 signature schemes
    error: Optional[str] = None  # Error message if validation failed
    certificateIssuer: Optional[str] = None  # Certificate issuer for detecting dev certificates


class ApkMetadata(BaseModel):
    versionName: str
    versionCode: int
    packageName: str
    minSdkVersion: Optional[int] = None
    targetSdkVersion: Optional[int] = None
    signature: SignatureInfo


class ValidationError(BaseModel):
    code: str
    message: str
    details: Optional[str] = None


class ApkValidationResponse(BaseModel):
    valid: bool
    metadata: Optional[ApkMetadata] = None
    warnings: List[str] = []
    errors: List[ValidationError] = []


class VersionCheckResponse(BaseModel):
    conflict: bool
    suggestedVersionCode: Optional[int] = None
    previousUploads: List[dict] = []
