import hashlib
import json
from typing import Any

from fastapi import Depends, Header, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models import IdempotencyKey
from app.db.session import get_db


async def pagination(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return {"page": page, "page_size": page_size, "offset": (page - 1) * page_size}


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


async def check_idempotency(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict | None:
    """Returns stored response dict if this key was already processed."""
    raw = (await request.body()).decode()
    request.state.idem_raw_body = raw
    if not idempotency_key:
        return None
    row = await db.get(IdempotencyKey, idempotency_key)
    if row is None:
        return None
    if row.user_id != user["id"]:
        raise HTTPException(status_code=403, detail="Idempotency key belongs to another user")
    if row.request_hash != _hash(raw):
        raise HTTPException(status_code=409, detail="Idempotency key reused with different payload")
    return {"__replay__": True, "status_code": row.status_code,
            "body": row.response_json}


async def store_idempotency(
    db: AsyncSession, request: Request, key: str | None, user_id: str,
    status_code: int, response: Any,
) -> None:
    if not key:
        return
    raw = getattr(request.state, "idem_raw_body", "")
    try:
        db.add(IdempotencyKey(key=key, user_id=user_id,
                              request_hash=_hash(raw),
                              response_json=json.loads(json.dumps(response)),
                              status_code=status_code))
        await db.commit()
    except Exception:
        await db.rollback()


def replay_or_none(result: dict | None):
    if result and result.get("__replay__"):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=result["status_code"], content=result["body"])
    return None
