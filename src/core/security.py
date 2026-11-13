from datetime import datetime, timedelta, timezone
import jwt
from src.core.config import get_settings
import logging

settings = get_settings()

logger = logging.getLogger(__name__)

def create_token(
        user_id: int, 
        expires_delta: timedelta | None = None,
        refresh: bool = False
    ) -> str:
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.jwt.token_expire))
    payload = {
        "sub": str(user_id), 
        "exp": expire, 
        "iat": datetime.now(timezone.utc)
    }
    if refresh: payload["type"] = "refresh"
    return jwt.encode(payload, settings.jwt.secret_key.get_secret_value(), algorithm=settings.jwt.crypto_algo)
