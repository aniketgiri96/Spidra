import secrets
import uuid

import bcrypt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth.models import (
    UserCreate, UserResponse, APIKeyCreate, APIKeyResponse, APIKeyCreated,
)
from api.auth.middleware import get_current_user, hash_api_key
from db.models import User, APIKey
from db.session import get_db

router = APIRouter()


@router.post("/register", response_model=UserResponse)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    user = User(
        id=uuid.uuid4(),
        email=data.email,
        hashed_password=hashed,
        plan="free",
        credits_remaining=500,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return UserResponse(
        id=str(user.id),
        email=user.email,
        plan=user.plan,
        credits_remaining=user.credits_remaining,
        created_at=user.created_at,
    )


@router.post("/keys", response_model=APIKeyCreated)
async def create_api_key(
    data: APIKeyCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    raw_key = f"sp_{secrets.token_hex(32)}"
    key_hash = hash_api_key(raw_key)

    api_key = APIKey(
        id=uuid.uuid4(),
        user_id=user.id,
        name=data.name,
        key_hash=key_hash,
        key_prefix=raw_key[:10],
    )
    db.add(api_key)
    await db.commit()

    return APIKeyCreated(key=raw_key, id=str(api_key.id), name=api_key.name)


@router.get("/keys", response_model=list[APIKeyResponse])
async def list_api_keys(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(APIKey).where(APIKey.user_id == user.id).order_by(APIKey.created_at.desc())
    )
    keys = result.scalars().all()
    return [
        APIKeyResponse(
            id=str(k.id), name=k.name, key_prefix=k.key_prefix,
            is_active=k.is_active, last_used=k.last_used, created_at=k.created_at,
        )
        for k in keys
    ]


@router.delete("/keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(APIKey).where(APIKey.id == uuid.UUID(key_id), APIKey.user_id == user.id)
    )
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(status_code=404, detail="API key not found")

    api_key.is_active = False
    await db.commit()
    return {"status": "revoked"}


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    return UserResponse(
        id=str(user.id), email=user.email, plan=user.plan,
        credits_remaining=user.credits_remaining, created_at=user.created_at,
    )
