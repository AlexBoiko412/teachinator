from datetime import datetime, timedelta

import bcrypt
from jose import JWTError, jwt

_ALGORITHM = "HS256"
_EXPIRE_DAYS = 30
_BCRYPT_MAX_BYTES = 72

def _secret() -> str:
    from core.config import get_settings
    return get_settings().secret_key

def hash_password(password: str) -> str:
    pw = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(pw, bcrypt.gensalt()).decode("utf-8")

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain.encode("utf-8")[:_BCRYPT_MAX_BYTES],
            hashed.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False

def create_access_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(days=_EXPIRE_DAYS)
    return jwt.encode({"sub": user_id, "exp": expire}, _secret(), algorithm=_ALGORITHM)

def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, _secret(), algorithms=[_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None
