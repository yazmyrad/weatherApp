from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
import jwt
from sqlalchemy.ext.asyncio import AsyncSession
from authlib.integrations.base_client import OAuthError
from typing import Annotated
import logging

from src.api.deps import get_current_user
from src.crud.user import delete_user, get_or_create_by_google
from src.core.security import create_token
from src.core.oauth import oauth
from src.core.database import get_db
from src.core.config import get_settings
from src.models.user import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/auth/google", tags=["authentication"])
settings = get_settings()

@router.get("/login")
async def google_login(request: Request):
    """Redirect to Google login page"""
    redirect_uri = settings.google.redirect_url
    return await oauth.google.authorize_redirect(request, redirect_uri)

@router.post("/logout", status_code=204)
async def google_logout(response: Response):
    response.delete_cookie(
        key="refresh_taken", 
        path="/api/v1/auth/google/refresh",
    )

@router.get("/callback")
async def google_callback(request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    try:
        token = await oauth.google.authorize_access_token(request)
        
        # Get user info from token
        user_info = token.get("userinfo")
        
        if not user_info:
            raise HTTPException(status_code=400, detail="Failed to get user info")
        
        # Extract user data
        google_id = user_info.get("sub")
        email = user_info.get("email")
        name = user_info.get("name", "")

        if not email:
            raise HTTPException(status_code=400, detail="Email not provided by Google")
        
        user = await get_or_create_by_google(db, google_id, email, name)
        
        # Create token and redirect
        access_token = create_token(user_id=user.id, expires_delta=timedelta(minutes=2))
        refresh_token = create_token(user_id=user.id, expires_delta=timedelta(minutes=5), refresh=True)
        
        redirect_url = f"{settings.domain.url}/auth/callback#token={access_token}"

        response = RedirectResponse(url=redirect_url, status_code=302)

        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,      
            secure=False,       # Set to True in production (HTTPS)
            samesite="lax",     # Protects against CSRF
            max_age=5*60, # 30 days - 30 * 24 * 60 * 60
            path="/api/v1/auth/google/refresh"
        )
        
        return response
        
    except OAuthError as e:
        # only catch the specific authlib failure
        raise HTTPException(status_code=400, detail=f"OAuth exchange failed: {str(e)}")

@router.post("/refresh")
async def refresh_access_token(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    try:
        refresh_token = request.cookies.get("refresh_token")
        if not refresh_token:
            raise
        try:
            payload = jwt.decode(
                refresh_token,
                settings.jwt.secret_key.get_secret_value(),
                algorithms=["HS256"],
            )
        except:
            raise

        user_id = int(payload.get("sub"))

        if not user_id:
            raise

        user = await db.get_one(User, int(user_id))
        new_access_token = create_token(user_id=user.id, expires_delta=timedelta(minutes=2))
        return {"access_token": new_access_token}
    except:
        raise HTTPException(401, detail="Unauthorized")

@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_account(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await delete_user(db, user.id)

    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(
        key="refresh_token",
        path="/api/v1/auth/google/refresh",
    )
    return response