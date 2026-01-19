"""
Service for AAB (Android App Bundle) validation and metadata extraction.
"""
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, List

from utils.logger import logger
from models.aab import (
    AabValidationResponse,
    AabMetadata,
    AabValidationError
)


class AABService:
    """Service for AAB validation and metadata extraction."""

    # Maximum AAB size for RuStore (5GB)
    MAX_AAB_SIZE = 5 * 1024 * 1024 * 1024  # 5GB in bytes

    async def validate_aab(self, file_path: str) -> AabValidationResponse:
        """
        Validate AAB file and extract metadata.

        Args:
            file_path: Path to AAB file

        Returns:
            AabValidationResponse with validation results
        """
        warnings = []
        errors = []

        try:
            path = Path(file_path)

            # Check if file exists
            if not path.exists():
                return AabValidationResponse(
                    valid=False,
                    errors=[AabValidationError(
                        code="FILE_NOT_FOUND",
                        message="AAB file not found",
                        details=f"File not found: {file_path}"
                    )],
                    requiresSignature=True
                )

            # Check file size (5GB max for AAB)
            file_size = path.stat().st_size
            if file_size > self.MAX_AAB_SIZE:
                return AabValidationResponse(
                    valid=False,
                    errors=[AabValidationError(
                        code="FILE_TOO_LARGE",
                        message="AAB file exceeds maximum size",
                        details=f"File size: {file_size} bytes, Maximum: {self.MAX_AAB_SIZE} bytes",
                        suggestion="Split the app into feature modules or reduce asset sizes"
                    )],
                    requiresSignature=True
                )

            # Check if it's a valid ZIP file (AAB is a ZIP)
            if not zipfile.is_zipfile(file_path):
                return AabValidationResponse(
                    valid=False,
                    errors=[AabValidationError(
                        code="INVALID_AAB_FORMAT",
                        message="File is not a valid AAB",
                        details="File is not a valid ZIP archive",
                        suggestion="Ensure the file is a valid Android App Bundle"
                    )],
                    requiresSignature=True
                )

            # Extract metadata
            metadata = self._extract_metadata(file_path)
            if not metadata:
                return AabValidationResponse(
                    valid=False,
                    errors=[AabValidationError(
                        code="INVALID_MANIFEST",
                        message="Failed to extract metadata from AAB",
                        details="Could not find or parse AndroidManifest.xml",
                        suggestion="Ensure the AAB was built correctly with valid manifest"
                    )],
                    requiresSignature=True
                )

            # Check for warnings
            if metadata.targetSdkVersion and metadata.targetSdkVersion < 31:
                warnings.append("Target SDK version is below 31 (Android 12)")

            return AabValidationResponse(
                valid=len(errors) == 0,
                metadata=metadata if len(errors) == 0 else None,
                warnings=warnings,
                errors=errors,
                requiresSignature=True  # AAB always requires signature files for RuStore
            )

        except Exception as e:
            logger.error(f"Error validating AAB: {str(e)}", exc_info=True)
            return AabValidationResponse(
                valid=False,
                errors=[AabValidationError(
                    code="VALIDATION_ERROR",
                    message="Failed to validate AAB",
                    details=str(e)
                )],
                requiresSignature=True
            )

    def _extract_metadata(self, file_path: str) -> Optional[AabMetadata]:
        """
        Extract metadata from AAB file.

        AAB structure:
        - base/manifest/AndroidManifest.xml - contains app metadata
        """
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                # Try to find AndroidManifest.xml in the base module
                manifest_path = 'base/manifest/AndroidManifest.xml'
                if manifest_path not in zf.namelist():
                    logger.warning(f"Could not find {manifest_path} in AAB")
                    return None

                # Extract and parse manifest
                with zf.open(manifest_path) as manifest_file:
                    # Android's binary XML format needs special handling
                    # For now, we'll do basic parsing
                    manifest_content = manifest_file.read()

                    # Try to parse as XML (may fail for binary XML)
                    try:
                        root = ET.fromstring(manifest_content)
                        return self._parse_manifest(root)
                    except ET.ParseError:
                        # Binary XML format - use simplified approach
                        # In production, you'd use a proper binary XML parser
                        logger.warning("Binary XML detected - extracting metadata from filename")
                        return self._extract_from_filename(file_path)

        except Exception as e:
            logger.error(f"Error extracting AAB metadata: {str(e)}")
            return None

    def _parse_manifest(self, root: ET.Element) -> Optional[AabMetadata]:
        """Parse metadata from XML manifest."""
        try:
            # Extract package name
            package_name = root.get('package', 'unknown')

            # Get version info from manifest
            version_code = root.get(
                '{http://schemas.android.com/apk/res/android}versionCode',
                '0'
            )
            version_name = root.get(
                '{http://schemas.android.com/apk/res/android}versionName',
                '1.0.0'
            )

            # Get SDK versions
            min_sdk = root.get(
                '{http://schemas.android.com/apk/res/android}minSdkVersion',
                '1'
            )
            target_sdk = root.get(
                '{http://schemas.android.com/apk/res/android}targetSdkVersion',
                None
            )

            return AabMetadata(
                packageName=package_name,
                versionName=version_name,
                versionCode=int(version_code) if version_code else 0,
                minSdkVersion=int(min_sdk) if min_sdk else None,
                targetSdkVersion=int(target_sdk) if target_sdk else None
            )

        except Exception as e:
            logger.error(f"Error parsing manifest: {str(e)}")
            return None

    def _extract_from_filename(self, file_path: str) -> Optional[AabMetadata]:
        """
        Fallback: Extract minimal metadata from filename.
        Format: appname-version.aab
        """
        try:
            path = Path(file_path)
            name = path.stem  # filename without extension

            # Try to extract version from filename
            parts = name.split('-')
            version_name = parts[-1] if len(parts) > 1 else '1.0.0'

            return AabMetadata(
                packageName='unknown',
                versionName=version_name,
                versionCode=1,
                minSdkVersion=None,
                targetSdkVersion=None
            )

        except Exception as e:
            logger.error(f"Error extracting from filename: {str(e)}")
            return None

    async def validate_signature_files(
        self,
        signature_zip_path: Optional[str] = None,
        certificate_pem_path: Optional[str] = None
    ) -> List[str]:
        """
        Validate AAB signature files.

        Args:
            signature_zip_path: Path to signature ZIP file (from PEPK)
            certificate_pem_path: Path to upload key certificate (PEM)

        Returns:
            List of error messages (empty if valid)
        """
        errors = []

        if not signature_zip_path:
            errors.append("Signature ZIP file is required for AAB upload")
        elif not Path(signature_zip_path).exists():
            errors.append(f"Signature ZIP file not found: {signature_zip_path}")

        if not certificate_pem_path:
            errors.append("Certificate PEM file is required for AAB upload")
        elif not Path(certificate_pem_path).exists():
            errors.append(f"Certificate PEM file not found: {certificate_pem_path}")

        return errors


# Singleton instance
aab_service = AABService()
