import logging
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.dependencies import get_current_user
from core.config import get_settings
from core.database import get_db
from core.security import create_access_token, hash_password, verify_password
from models.user import User
from schemas.user import UserResponse
from services.spark_service import SparkService

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()
spark_service = SparkService()
logger = logging.getLogger(__name__)

_COOKIE_NAME = "access_token"
_COOKIE_MAX_AGE = 60 * 60 * 24 * 30

def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=_COOKIE_NAME,
        value=token,
        max_age=_COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    username: str | None = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    data: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    if len(data.password) < 8:
        raise HTTPException(status_code=422, detail="Пароль має бути не менше 8 символів")

    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Користувач з таким email вже існує")

    user = User(
        email=data.email,
        username=data.username or data.email.split("@")[0],
        password_hash=hash_password(data.password),
    )
    db.add(user)
    await db.flush()

    await spark_service.claim_daily_bonus(db, user.id)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(user.id)
    _set_auth_cookie(response, token)

    logger.info("Registered | id=%s email=%s", user.id, user.email)
    return user

@router.post("/login", response_model=UserResponse)
async def login(
    data: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not user.password_hash or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неправильний email або пароль")

    await spark_service.claim_daily_bonus(db, user.id)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(user.id)
    _set_auth_cookie(response, token)

    logger.info("Login | id=%s", user.id)
    return user

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(key=_COOKIE_NAME, path="/")
    return {"message": "Logged out"}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.get("/google")
async def google_login():
    if not settings.google_client_id:
        raise HTTPException(status_code=501, detail="Google OAuth не налаштовано")

    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account",
    }
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)
    return RedirectResponse(url=url)

@router.get("/google/callback")
async def google_callback(
    code: str,
    db: AsyncSession = Depends(get_db),
):
    if not settings.google_client_id:
        raise HTTPException(status_code=501, detail="Google OAuth не налаштовано")

    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
        )

    if token_resp.status_code != 200:
        logger.error("Google token exchange failed: %s", token_resp.text)
        raise HTTPException(status_code=400, detail="Google OAuth: помилка обміну токенів")

    access_token = token_resp.json().get("access_token")

    async with httpx.AsyncClient() as client:
        info_resp = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )

    if info_resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Google OAuth: не вдалося отримати профіль")

    info = info_resp.json()
    google_id: str = info["id"]
    email: str = info.get("email", "")
    username: str = info.get("name") or (email.split("@")[0] if email else "user")

    result = await db.execute(select(User).where(User.google_id == google_id))
    user = result.scalar_one_or_none()

    if not user and email:
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user:
            user.google_id = google_id

    if not user:
        user = User(email=email or None, username=username, google_id=google_id)
        db.add(user)
        await db.flush()

    await spark_service.claim_daily_bonus(db, user.id)
    await db.commit()

    token = create_access_token(user.id)
    redirect = RedirectResponse(url=settings.frontend_url)
    _set_auth_cookie(redirect, token)

    logger.info("Google OAuth success | id=%s email=%s", user.id, email)
    return redirect
