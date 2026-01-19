
def _generate_signature(self, timestamp: str) -> str:
    if not self.private_key or not self.key_id:
        raise ValueError("Private key or keyId not configured")
    
    message = f"{self.key_id}{timestamp}"
    logger.debug(f"Message to sign: {message}")
    
    # Calculate SHA512 hash
    import base64
    from hashlib import sha512
    message_hash = sha512(message.encode()).digest()
    
    # Sign hash with RSA private key using PKCS1v15 padding
    signature = self.private_key.sign(
        message_hash,
        padding.PKCS1v15(),
        hashes.SHA512()
    )
    
    # Encode to Base64
    signature_b64 = base64.b64encode(signature).decode()
    
    logger.debug(f"Signature generated (first 50 chars): {signature_b64[:50]}...")

    return signature_b64
