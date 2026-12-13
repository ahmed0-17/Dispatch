from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import jwt
from app.core.database import get_db
from app.core.security import hash_password, verify_password, decode_token, issue_token_pair
from app.core.config import settings
from app.models import Organization, User, RefreshToken
from app.schemas.auth import RegisterRequest, LoginRequest, RefreshRequest, TokenResponse, UserResponse
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


async def _persist_refresh(db: AsyncSession, user_id, jti: str):
    db.add(RefreshToken(
        user_id=user_id, jti=jti,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    ))


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    email = payload.email.lower()
    if await db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "Email is already registered")
    if await db.scalar(select(Organization.id).where(Organization.name == payload.organization_name)):
        raise HTTPException(409, "Organization name is already in use")
    organization = Organization(name=payload.organization_name)
    db.add(organization)
    await db.flush()
    user = User(organization_id=organization.id, email=email, full_name=payload.full_name,
                password_hash=hash_password(payload.password), role="admin")
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    access, refresh, jti = issue_token_pair(str(user.id))
    await _persist_refresh(db, user.id, jti)
    await db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    unauthorized = HTTPException(401, "Invalid refresh token")
    try:
        claims = decode_token(payload.refresh_token)
        if claims.get("type") != "refresh":
            raise unauthorized
        user_id = claims["sub"]
        jti = claims["jti"]
    except (jwt.InvalidTokenError, KeyError):
        raise unauthorized
    stored = await db.scalar(select(RefreshToken).where(
        RefreshToken.jti == jti, RefreshToken.revoked_at.is_(None),
        RefreshToken.expires_at > datetime.now(timezone.utc),
    ))
    if stored is None:
        raise unauthorized
    stored.revoked_at = datetime.now(timezone.utc)
    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized
    access, refresh_token, new_jti = issue_token_pair(str(user.id))
    await _persist_refresh(db, user.id, new_jti)
    await db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh_token)


@router.post("/logout", status_code=204)
async def logout(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        claims = decode_token(payload.refresh_token)
        if claims.get("type") != "refresh":
            return
        stored = await db.scalar(select(RefreshToken).where(RefreshToken.jti == claims.get("jti")))
        if stored and stored.revoked_at is None:
            stored.revoked_at = datetime.now(timezone.utc)
            await db.commit()
    except jwt.InvalidTokenError:
        pass


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user)):
    return user
