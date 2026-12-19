"""Password hashing with the Argon2id PHC implementation in cryptography.

The PHC string carries algorithm parameters and a random per-password salt.
No custom cryptographic primitive or password truncation is used.
"""
from __future__ import annotations

import secrets

from cryptography.exceptions import InvalidKey, UnsupportedAlgorithm
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
_ARGON2_MEMORY_COST_KIB = 64 * 1024
_ARGON2_ITERATIONS = 3
_ARGON2_LANES = 4
_ARGON2_OUTPUT_LENGTH = 32


def validate_password_policy(password: str) -> None:
    if not isinstance(password, str):
        raise ValueError("Senha inválida")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError("A senha deve ter pelo menos 12 caracteres")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError("A senha deve ter no máximo 128 caracteres")


def hash_password(password: str) -> str:
    validate_password_policy(password)
    hasher = Argon2id(
        salt=secrets.token_bytes(16),
        length=_ARGON2_OUTPUT_LENGTH,
        iterations=_ARGON2_ITERATIONS,
        lanes=_ARGON2_LANES,
        memory_cost=_ARGON2_MEMORY_COST_KIB,
    )
    return hasher.derive_phc_encoded(password.encode("utf-8"))


def verify_password(password: str, encoded_hash: str | None) -> bool:
    if not encoded_hash:
        return False
    try:
        Argon2id.verify_phc_encoded(password.encode("utf-8"), encoded_hash)
        return True
    except (InvalidKey, ValueError, TypeError, UnsupportedAlgorithm):
        return False
