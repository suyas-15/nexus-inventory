from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError


password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Password ko secure Argon2 hash mein convert karta hai."""
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Entered password ko stored hash se verify karta hai."""
    try:
        return password_hasher.verify(hashed_password, password)
    except (VerifyMismatchError, VerificationError):
        return False
