import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, List, Dict

from androguard.core.bytecodes.apk import APK

from utils.logger import logger
from models.apk import (
    ApkValidationResponse,
    ApkMetadata,
    SignatureInfo,
    ValidationError,
    VersionCheckResponse
)


class APKService:
    """Service for APK validation and metadata extraction."""

    # Maximum APK size for RuStore (500MB)
    MAX_APK_SIZE = 500 * 1024 * 1024  # 500MB in bytes

    async def validate_apk(self, file_path: str) -> ApkValidationResponse:
        """
        Validate APK file and extract metadata.

        Args:
            file_path: Path to APK file

        Returns:
            ApkValidationResponse with validation results
        """
        warnings = []
        errors = []

        logger.info(f"[APK-VALIDATE] ===== Starting APK validation =====")
        logger.info(f"[APK-VALIDATE] File: {file_path}")

        try:
            path = Path(file_path)

            # Check if file exists
            logger.debug(f"[APK-VALIDATE] Checking file existence...")
            if not path.exists():
                logger.error(f"[APK-VALIDATE] ❌ File not found: {file_path}")
                return ApkValidationResponse(
                    valid=False,
                    errors=[ValidationError(
                        code="FILE_NOT_FOUND",
                        message="APK file not found",
                        details=f"File not found: {file_path}"
                    )]
                )

            # Check file size
            logger.debug(f"[APK-VALIDATE] Checking file size...")
            file_size = path.stat().st_size
            file_size_mb = file_size / (1024 * 1024)
            logger.info(f"[APK-VALIDATE] File size: {file_size_mb:.2f} MB ({file_size} bytes)")

            if file_size > self.MAX_APK_SIZE:
                logger.error(f"[APK-VALIDATE] ❌ File too large: {file_size_mb:.2f} MB > {self.MAX_APK_SIZE / (1024*1024):.0f} MB")
                return ApkValidationResponse(
                    valid=False,
                    errors=[ValidationError(
                        code="FILE_TOO_LARGE",
                        message="APK file exceeds maximum size",
                        details=f"File size: {file_size} bytes, Maximum: {self.MAX_APK_SIZE} bytes"
                    )]
                )

            # Check if it's a valid ZIP file (APK is a ZIP)
            logger.debug(f"[APK-VALIDATE] Checking if file is valid ZIP (APK format)...")
            if not zipfile.is_zipfile(file_path):
                logger.error(f"[APK-VALIDATE] ❌ Invalid APK format - not a valid ZIP file")
                return ApkValidationResponse(
                    valid=False,
                    errors=[ValidationError(
                        code="INVALID_APK_FORMAT",
                        message="File is not a valid APK",
                        details="File is not a valid ZIP archive"
                    )]
                )
            logger.info(f"[APK-VALIDATE] ✅ Valid ZIP format confirmed")

            # Parse APK with androguard
            logger.info(f"[APK-VALIDATE] Parsing APK with androguard...")
            apk = APK(file_path)
            logger.info(f"[APK-VALIDATE] ✅ APK parsed successfully")

            # Extract metadata
            logger.debug(f"[APK-VALIDATE] Extracting metadata...")
            metadata = self._extract_metadata(apk)

            logger.info(f"[APK-VALIDATE] Extracted metadata:")
            logger.info(f"[APK-VALIDATE]   Package: {metadata.packageName}")
            logger.info(f"[APK-VALIDATE]   Version: {metadata.versionName} ({metadata.versionCode})")
            logger.info(f"[APK-VALIDATE]   Min SDK: {metadata.minSdkVersion}")
            logger.info(f"[APK-VALIDATE]   Target SDK: {metadata.targetSdkVersion}")

            # Validate signature
            logger.info(f"[APK-VALIDATE] Validating signature...")
            signature_info = self._validate_signature(apk)
            metadata.signature = signature_info

            if not signature_info.valid:
                logger.error(f"[APK-VALIDATE] ❌ Signature validation FAILED: {signature_info.error}")
                errors.append(ValidationError(
                    code="INVALID_SIGNATURE",
                    message="APK signature is invalid or missing",
                    details=signature_info.error or "APK must be signed with a valid certificate"
                ))
            else:
                logger.info(f"[APK-VALIDATE] ✅ Signature validation PASSED")

            # Check for warnings
            if metadata.targetSdkVersion and metadata.targetSdkVersion < 31:
                warning_msg = "Target SDK version is below 31 (Android 12)"
                warnings.append(warning_msg)
                logger.warning(f"[APK-VALIDATE] ⚠️  {warning_msg}")

            # Check for development certificate warning
            cert_issuer_str = getattr(signature_info, 'certificateIssuer', '')
            if cert_issuer_str:
                cert_issuer_lower = cert_issuer_str.lower()
                dev_indicators = ['debug', 'development', 'androiddebug', 'test']
                for indicator in dev_indicators:
                    if indicator in cert_issuer_lower:
                        warning_msg = (
                            "⚠️ APK is signed with a DEVELOPMENT certificate. "
                            "RuStore requires a RELEASE certificate registered in RuStore Console. "
                            f"Certificate issuer contains: '{indicator}'. "
                            "This will likely cause upload failure."
                        )
                        warnings.append(warning_msg)
                        logger.warning(f"[APK-VALIDATE] ⚠️  {warning_msg}")
                        break
                logger.warning(f"[APK-VALIDATE] ⚠️  {warning_msg}")
                warnings.append(warning_msg)

            # Final result
            is_valid = len(errors) == 0
            logger.info(f"[APK-VALIDATE] ===== Validation complete: {'PASSED ✅' if is_valid else 'FAILED ❌'} =====")
            logger.info(f"[APK-VALIDATE] Valid: {is_valid}, Warnings: {len(warnings)}, Errors: {len(errors)}")

            return ApkValidationResponse(
                valid=is_valid,
                metadata=metadata if is_valid else None,
                warnings=warnings,
                errors=errors
            )

        except Exception as e:
            logger.error(f"[APK-VALIDATE] ❌ Error validating APK: {str(e)}", exc_info=True)
            return ApkValidationResponse(
                valid=False,
                errors=[ValidationError(
                    code="VALIDATION_ERROR",
                    message="Failed to validate APK",
                    details=str(e)
                )]
            )

    def _extract_metadata(self, apk: APK) -> ApkMetadata:
        """Extract metadata from APK object."""
        return ApkMetadata(
            versionName=apk.get_androidversion_name() or "unknown",
            versionCode=apk.get_androidversion_code() or 0,
            packageName=apk.get_package() or "unknown",
            minSdkVersion=apk.get_min_sdk_version(),
            targetSdkVersion=apk.get_target_sdk_version(),
            signature=SignatureInfo(valid=False)  # Will be filled by _validate_signature
        )

    def _validate_signature(self, apk: APK) -> SignatureInfo:
        """
        Validate APK signature.

        CRITICAL: RuStore requires v1 (JAR) signature scheme.
        This method detects v1, v2, v3 signature schemes and ensures v1 is present.
        """
        try:
            logger.info("[APK-SIGNATURE] Starting signature validation")

            # Check if APK is signed
            logger.debug("[APK-SIGNATURE] Checking if APK is signed...")
            is_signed = apk.is_signed()
            logger.info(f"[APK-SIGNATURE] APK signed: {is_signed}")

            if not is_signed:
                logger.error("[APK-SIGNATURE] ❌ APK is not signed - REJECTED")
                return SignatureInfo(
                    valid=False,
                    error="APK is not signed"
                )

            # Check for each signature scheme
            logger.debug("[APK-SIGNATURE] Checking signature schemes...")
            has_v1 = apk.is_signed_v1()
            has_v2 = apk.is_signed_v2()
            has_v3 = apk.is_signed_v3()

            logger.info(f"[APK-SIGNATURE] Signature schemes detected:")
            logger.info(f"[APK-SIGNATURE]   ✓ v1 (JAR Signature):  {has_v1} {'✅ REQUIRED' if has_v1 else '❌ MISSING!'}")
            logger.info(f"[APK-SIGNATURE]   ✓ v2 (APK Signature v2): {has_v2}")
            logger.info(f"[APK-SIGNATURE]   ✓ v3 (APK Signature v3): {has_v3}")

            # v1 signature is REQUIRED by RuStore
            if not has_v1:
                logger.error("[APK-SIGNATURE] ❌ v1 signature MISSING - RuStore will reject this APK!")
                logger.warning("[APK-SIGNATURE] Tip: Re-sign APK with --v1-signing-enabled true")
                return SignatureInfo(
                    valid=False,
                    error="APK missing v1 (JAR) signature required by RuStore",
                    signatureSchemes={"v1": False, "v2": has_v2, "v3": has_v3}
                )

            logger.info("[APK-SIGNATURE] ✅ v1 signature present - APK acceptable for RuStore")

            # Get certificate fingerprint
            logger.debug("[APK-SIGNATURE] Extracting certificate information...")
            signatures = apk.get_signatures()

            if not signatures:
                logger.error("[APK-SIGNATURE] ❌ No signatures found despite is_signed()=True")
                return SignatureInfo(
                    valid=False,
                    error="No signatures found",
                    signatureSchemes={"v1": has_v1, "v2": has_v2, "v3": has_v3}
                )

            # get_signatures() returns list of bytes, need to use get_certificates() instead
            logger.debug("[APK-SIGNATURE] Getting certificates from APK...")
            certificates = apk.get_certificates()

            if not certificates:
                logger.error("[APK-SIGNATURE] ❌ No certificates found")
                return SignatureInfo(
                    valid=False,
                    error="No certificates found",
                    signatureSchemes={"v1": has_v1, "v2": has_v2, "v3": has_v3}
                )

            # Get first certificate's SHA256 fingerprint
            cert = certificates[0]
            logger.debug(f"[APK-SIGNATURE] Certificate type: {type(cert)}")

            # Try to get fingerprint - different methods depending on certificate format
            fingerprint = None
            try:
                # Method 1: Try sha256_fingerprint() method
                if hasattr(cert, 'sha256_fingerprint'):
                    fingerprint = cert.sha256_fingerprint()
                    logger.debug("[APK-SIGNATURE] Got fingerprint via sha256_fingerprint() method")
                # Method 2: Calculate from DER encoding
                elif hasattr(cert, 'payload'):
                    # For x509 certificates
                    from cryptography.hazmat.backends import default_backend
                    from cryptography.hazmat.primitives import serialization
                    from cryptography.hazmat.primitives import hashes

                    cert_der = cert.payload
                    cert_obj = default_backend().load_pem_x509_certificate(cert_der)
                    fingerprint = cert_obj.fingerprint(hashes.SHA256()).hex()
                    logger.debug("[APK-SIGNATURE] Got fingerprint via cryptography library")
                else:
                    # Fallback: Use hash of the bytes
                    import hashlib
                    cert_bytes = cert if isinstance(cert, bytes) else cert.payload
                    fingerprint = hashlib.sha256(cert_bytes).hexdigest()
                    logger.debug("[APK-SIGNATURE] Got fingerprint via hashlib.sha256()")
            except Exception as e:
                logger.warning(f"[APK-SIGNATURE] Could not extract fingerprint: {str(e)}")
                # Fallback to hash of signature bytes
                import hashlib
                sig_bytes = signatures[0] if signatures else b''
                fingerprint = hashlib.sha256(sig_bytes).hexdigest()
                logger.debug("[APK-SIGNATURE] Using signature bytes hash as fingerprint")

            if not fingerprint:
                logger.error("[APK-SIGNATURE] ❌ Failed to extract certificate fingerprint")
                return SignatureInfo(
                    valid=False,
                    error="Failed to extract certificate fingerprint",
                    signatureSchemes={"v1": has_v1, "v2": has_v2, "v3": has_v3}
                )

            # Format fingerprint for display (AA:BB:CC... format)
            fingerprint_formatted = ':'.join([fingerprint[i:i+2].upper() for i in range(0, min(len(fingerprint), 64), 2)])

            logger.info(f"[APK-SIGNATURE] Certificate SHA-256: {fingerprint_formatted}")
            logger.info(f"[APK-SIGNATURE] Certificate SHA-256 (raw):  {fingerprint}")

            # Additional certificate details
            cert_issuer_str = ""
            try:
                if hasattr(cert, 'issuer'):
                    cert_issuer = cert.issuer
                    cert_issuer_str = str(cert_issuer)
                    logger.debug(f"[APK-SIGNATURE] Issuer: {cert_issuer}")
                if hasattr(cert, 'subject'):
                    cert_subject = cert.subject
                    logger.debug(f"[APK-SIGNATURE] Subject: {cert_subject}")
            except Exception as e:
                logger.debug(f"[APK-SIGNATURE] Could not extract issuer/subject: {str(e)}")

            # Check if this is a development/debug certificate
            is_dev_cert = False
            dev_indicators = ['debug', 'development', 'androiddebug', 'test']
            cert_issuer_lower = cert_issuer_str.lower()

            for indicator in dev_indicators:
                if indicator in cert_issuer_lower:
                    is_dev_cert = True
                    logger.warning(f"[APK-SIGNATURE] ⚠️  Development certificate detected (contains '{indicator}')")
                    logger.warning("[APK-SIGNATURE] ⚠️  RuStore requires RELEASE certificate!")
                    break

            logger.info("[APK-SIGNATURE] ✅ Signature validation PASSED")

            return SignatureInfo(
                valid=True,
                certificateFingerprint=f"SHA256:{fingerprint}",
                signatureSchemes={"v1": True, "v2": has_v2, "v3": has_v3},
                certificateIssuer=cert_issuer_str  # Add issuer for validation
            )

        except Exception as e:
            logger.error(f"[APK-SIGNATURE] ❌ Error during signature validation: {str(e)}", exc_info=True)
            return SignatureInfo(
                valid=False,
                error=f"Signature validation error: {str(e)}"
            )

    async def check_version_conflict(
        self,
        version_code: int,
        package_name: str
    ) -> VersionCheckResponse:
        """
        Check if versionCode conflicts with previous uploads.

        Args:
            version_code: Version code to check
            package_name: Package name

        Returns:
            VersionCheckResponse with conflict information
        """
        from .history_service import history_service

        try:
            # Get history for this package
            history = await history_service.get_history(
                search=package_name,
                limit=1000
            )

            # Filter by package name (from APK metadata in history)
            previous_uploads = []
            max_version_code = 0

            for item in history.items:
                # Check if this is the same app
                # In real implementation, we'd store packageName in history
                if item.version.code == version_code:
                    previous_uploads.append({
                        "id": item.id,
                        "versionName": item.version.name,
                        "versionCode": item.version.code,
                        "timestamp": item.timestamp.isoformat()
                    })

                if item.version.code > max_version_code:
                    max_version_code = item.version.code

            conflict = len(previous_uploads) > 0
            suggested_version_code = max_version_code + 1 if conflict else None

            return VersionCheckResponse(
                conflict=conflict,
                suggestedVersionCode=suggested_version_code,
                previousUploads=previous_uploads
            )

        except Exception as e:
            logger.error(f"Error checking version conflict: {str(e)}", exc_info=True)
            return VersionCheckResponse(
                conflict=False,
                previousUploads=[]
            )


apk_service = APKService()
