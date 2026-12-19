import uuid
from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException

from app.core.config import settings
from app.core.security import create_dev_token, get_current_user, verify_token
from app.schemas.auth import (AuthDevLoginRequest, AuthVerifyRequest,
                              AuthVerifyResponse, TokenResponse)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/verify", response_model=AuthVerifyResponse)
async def verify(body: AuthVerifyRequest):
    payload = verify_token(body.token)
    return AuthVerifyResponse(user_id=payload.get("sub", ""),
                              email=payload.get("email", ""))


@router.post("/dev-login", response_model=TokenResponse)
async def dev_login(body: AuthDevLoginRequest):
    """Dev-mode login. Only enabled when AUTH_MODE=dev."""
    if settings.auth_mode != "dev":
        raise HTTPException(status_code=404, detail="Not found")
    user_id = str(uuid.uuid5(uuid.NAMESPACE_URL, body.email.lower()))
    token = create_dev_token(user_id, body.email)
    return TokenResponse(access_token=token)


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {"id": user["id"], "email": user["email"]}
