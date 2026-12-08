# backend/app/core/crypto.py
"""
Cifra e hash de documentos (CPF/CNPJ).
- Cifra simétrica com AES-GCM (chave de 32 bytes em base64).
- Hash SHA-256 (para busca exata, sem descriptografar).
"""
import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings


def _get_key() -> bytes:
    settings = get_settings()
    raw = settings.document_encryption_key.get_secret_value()
    key = base64.b64decode(raw)
    if len(key) != 32:
        raise ValueError("DOCUMENT_ENCRYPTION_KEY deve ter 32 bytes (base64).")
    return key


def encrypt_document(plain: str) -> str:
    """Cifra o documento e retorna base64(nonce + ciphertext)."""
    key = _get_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ct = aesgcm.encrypt(nonce, plain.encode("utf-8"), None)
    return base64.b64encode(nonce + ct).decode("ascii")


def decrypt_document(encrypted_b64: str) -> str:
    """Descriptografa o documento."""
    key = _get_key()
    aesgcm = AESGCM(key)
    raw = base64.b64decode(encrypted_b64)
    nonce, ct = raw[:12], raw[12:]
    return aesgcm.decrypt(nonce, ct, None).decode("utf-8")


def hash_document(plain: str) -> str:
    """SHA-256 do documento normalizado (só dígitos)."""
    normalized = "".join(c for c in plain if c.isdigit())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()