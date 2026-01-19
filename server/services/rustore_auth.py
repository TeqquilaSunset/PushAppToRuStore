"""
RuStore Authentication Module

Handles JWE token generation for RuStore API authentication.
Uses RSA-SHA512 signature.
"""

import base64
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA512

from utils.config import config
from utils.logger import logger


class RuStoreAuth:
    """
    RuStore authentication handler.

    Generates JWE tokens using RSA private key signing.
    """

    def __init__(
        self,
        private_key_pem: Optional[str] = None,
        key_id: Optional[str] = None
    ):
        """
        Initialize RuStore authentication.

        Args:
            private_key_pem: RSA private key in base64-DER format
            key_id: Key identifier from RuStore Console
        """
        self.key_id = key_id or config.RUSTORE_KEY_ID
        self.private_key_base64 = None  # Store original base64 key
        self.private_key = None  # Crypto RSA key object

        if private_key_pem:
            try:
                self.private_key_base64 = private_key_pem
                self.private_key = self._load_private_key(private_key_pem)
                logger.info(f"[RuStoreAuth] Loaded private key, key_id: {self.key_id}")
            except Exception as e:
                logger.error(f"[RuStoreAuth] Failed to load private key: {e}")
        elif config.RUSTORE_PRIVATE_KEY:
            try:
                self.private_key_base64 = config.RUSTORE_PRIVATE_KEY
                self.private_key = self._load_private_key(config.RUSTORE_PRIVATE_KEY)
                logger.info(f"[RuStoreAuth] Loaded private key from config, key_id: {self.key_id}")
            except Exception as e:
                logger.error(f"[RuStoreAuth] Failed to load private key from config: {e}")

    def _load_private_key(self, key_base64: str) -> RSA.RsaKey:
        """
        Load RSA private key from base64-DER format using pycryptodome.

        Args:
            key_base64: Private key in base64-DER format (without PEM headers)

        Returns:
            RSA key object from pycryptodome
        """
        logger.debug(f"[RuStoreAuth] Loading private key (length: {len(key_base64)})")

        # Decode base64 to get DER data
        der_data = base64.b64decode(key_base64)

        # Import key using Crypto (as in RuStore example)
        private_key = RSA.import_key(der_data)

        logger.debug("[RuStoreAuth] Private key loaded successfully")
        return private_key

    def get_auth_payload(self) -> Dict[str, str]:
        """
        Generate authentication payload for JWE token.

        Returns:
            Dict with keyId, timestamp, and signature
        """
        if not self.private_key or not self.key_id:
            raise ValueError("Private key or keyId not configured")

        # Generate timestamp with milliseconds (as in RuStore example)
        timestamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds')

        # Generate signature
        signature = self._generate_signature(timestamp)

        payload = {
            "keyId": self.key_id,
            "timestamp": timestamp,
            "signature": signature
        }

        logger.debug(f"[RuStoreAuth] Auth payload generated: keyId={self.key_id}, timestamp={timestamp}")
        return payload

    def _generate_signature(self, timestamp: str) -> str:
        """
        Generate RSA-SHA512 signature for authentication using pycryptodome.

        Args:
            timestamp: Timestamp string

        Returns:
            Base64-encoded signature
        """
        if not self.private_key or not self.key_id:
            raise ValueError("Private key or keyId not configured")

        # Create message to sign (keyId + timestamp)
        message_to_sign = f"{self.key_id}{timestamp}"
        logger.debug(f"[RuStoreAuth] Message to sign: {message_to_sign}")

        # Calculate SHA512 hash
        hash_obj = SHA512.new(message_to_sign.encode('utf-8'))

        # Sign hash with RSA private key using PKCS1v15 (as in RuStore example)
        signer = pkcs1_15.new(self.private_key)
        signature_bytes = signer.sign(hash_obj)

        # Encode to Base64
        signature_b64 = base64.b64encode(signature_bytes).decode('utf-8')

        logger.debug(f"[RuStoreAuth] Signature generated (first 50 chars): {signature_b64[:50]}...")
        return signature_b64

    async def get_jwe_token(self, session) -> str:
        """
        Obtain JWE token from RuStore auth service.

        Args:
            session: aiohttp ClientSession

        Returns:
            JWE token string
        """
        auth_payload = self.get_auth_payload()

        url = config.RUSTORE_AUTH_URL
        headers = {"Content-Type": "application/json"}

        logger.info(f"[RuStoreAuth] Requesting JWE token from {url}")

        async with session.post(url, json=auth_payload, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                token = data.get("body", {}).get("jwe")

                if token:
                    logger.info("[RuStoreAuth] JWE token obtained successfully")
                    return token
                else:
                    logger.error(f"[RuStoreAuth] No token in response: {data}")
                    raise ValueError("No JWE token in response")
            else:
                error_text = await response.text()
                logger.error(f"[RuStoreAuth] Failed to get token: {response.status} - {error_text}")
                raise ValueError(f"Failed to get JWE token: {response.status}")


# Singleton instance
rustore_auth = RuStoreAuth()
