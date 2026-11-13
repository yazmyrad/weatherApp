from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
import logging

from src.core.config import get_settings
from src.core.database import get_db
from src.models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()
security = HTTPBearer(scheme_name="BearerAuth")

async def get_current_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
):
    try:
        token = credentials.credentials
        payload = jwt.decode(
            token,
            settings.jwt.secret_key.get_secret_value(),
            algorithms=[settings.jwt.crypto_algo],
        )
        user_id = int(payload.get("sub"))
        user = await db.get_one(User, int(user_id))
        return user
    except:
        raise HTTPException(401, detail="Unauthorized")


async def get_user_from_token(
    refresh_token: str | None,
    access_token: str | None,
    db: Annotated[AsyncSession, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> User:
    if not refresh_token and not access_token:
        raise
    

    """Get current user from JWT token"""
    token = credentials.credentials
    try:
        payload = jwt.decode(
            token,
            settings.jwt.secret_key.get_secret_value(),
            algorithms=[settings.jwt.crypto_algo],
        )
    except:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = await db.get(User, int(user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return user

