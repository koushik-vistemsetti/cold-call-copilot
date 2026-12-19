from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import pagination
from app.core.security import get_current_user
from app.db.models import Playbook
from app.db.session import get_db
from app.schemas.playbooks import PlaybookCreate, PlaybookOut, PlaybookUpdate

router = APIRouter(prefix="/playbooks", tags=["playbooks"])


@router.get("", response_model=dict)
async def list_playbooks(kind: str | None = Query(default=None, pattern="^(pitch|objection)$"),
                         pg: dict = Depends(pagination),
                         db: AsyncSession = Depends(get_db),
                         user: dict = Depends(get_current_user)):
    stmt = select(Playbook).where(Playbook.user_id == user["id"])
    count_stmt = select(func.count(Playbook.id)).where(Playbook.user_id == user["id"])
    if kind:
        stmt = stmt.where(Playbook.kind == kind)
        count_stmt = count_stmt.where(Playbook.kind == kind)
    total = await db.scalar(count_stmt) or 0
    items = (await db.execute(
        stmt.order_by(Playbook.created_at.desc())
        .offset(pg["offset"]).limit(pg["page_size"]))).scalars().all()
    return {"items": [PlaybookOut.model_validate(p) for p in items],
            "total": total, "page": pg["page"], "page_size": pg["page_size"]}


@router.post("", response_model=PlaybookOut, status_code=201)
async def create_playbook(body: PlaybookCreate,
                          db: AsyncSession = Depends(get_db),
                          user: dict = Depends(get_current_user)):
    p = Playbook(user_id=user["id"], **body.model_dump())
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


async def _get_owned(db: AsyncSession, playbook_id: str, user_id: str) -> Playbook:
    p = await db.get(Playbook, playbook_id)
    if not p or p.user_id != user_id:
        raise HTTPException(status_code=404, detail="Playbook not found")
    return p


@router.get("/{playbook_id}", response_model=PlaybookOut)
async def get_playbook(playbook_id: str,
                       db: AsyncSession = Depends(get_db),
                       user: dict = Depends(get_current_user)):
    return await _get_owned(db, playbook_id, user["id"])


@router.put("/{playbook_id}", response_model=PlaybookOut)
async def update_playbook(playbook_id: str, body: PlaybookUpdate,
                          db: AsyncSession = Depends(get_db),
                          user: dict = Depends(get_current_user)):
    p = await _get_owned(db, playbook_id, user["id"])
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    await db.commit()
    await db.refresh(p)
    return p


@router.delete("/{playbook_id}", status_code=204)
async def delete_playbook(playbook_id: str,
                          db: AsyncSession = Depends(get_db),
                          user: dict = Depends(get_current_user)):
    p = await _get_owned(db, playbook_id, user["id"])
    await db.delete(p)
    await db.commit()
