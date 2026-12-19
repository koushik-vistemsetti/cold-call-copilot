import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

bearer = HTTPBearer(auto_error=False)


def create_dev_token(user_id: str, email: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": "authenticated",
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def verify_token(token: str) -> dict:
    """Verify a JWT. Supports Supabase HS256 secret or dev secret."""
    secrets = []
    if settings.supabase_jwt_secret:
        secrets.append(settings.supabase_jwt_secret)
    secrets.append(settings.jwt_secret)
    last_exc: Exception | None = None
    for secret in secrets:
        try:
            return jwt.decode(token, secret, algorithms=["HS256"],
                              audience="authenticated")
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.PyJWTError as e:
            last_exc = e
    raise HTTPException(status_code=401, detail="Invalid token") from last_exc


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict:
    if creds is None:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    payload = verify_token(creds.credentials)
    return {"id": payload.get("sub") or str(uuid.uuid4()),
            "email": payload.get("email", "")}
