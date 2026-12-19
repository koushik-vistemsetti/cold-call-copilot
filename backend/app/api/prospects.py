from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import pagination
from app.core.security import get_current_user
from app.db.models import Prospect
from app.db.session import get_db
from app.schemas.prospects import (Page, ProspectCreate, ProspectOut,
                                   ProspectUpdate)

router = APIRouter(prefix="/prospects", tags=["prospects"])


@router.get("", response_model=Page)
async def list_prospects(
    status: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=100),
    pg: dict = Depends(pagination),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    stmt = select(Prospect).where(Prospect.user_id == user["id"])
    count_stmt = select(func.count(Prospect.id)).where(Prospect.user_id == user["id"])
    if status:
        stmt = stmt.where(Prospect.status == status)
        count_stmt = count_stmt.where(Prospect.status == status)
    if q:
        like = f"%{q}%"
        stmt = stmt.where((Prospect.name.ilike(like)) | (Prospect.company.ilike(like)))
        count_stmt = count_stmt.where((Prospect.name.ilike(like)) | (Prospect.company.ilike(like)))
    stmt = stmt.order_by(Prospect.created_at.desc()).offset(pg["offset"]).limit(pg["page_size"])
    total = await db.scalar(count_stmt) or 0
    items = (await db.execute(stmt)).scalars().all()
    return {"items": [ProspectOut.model_validate(p) for p in items],
            "total": total, "page": pg["page"], "page_size": pg["page_size"]}


@router.post("", response_model=ProspectOut, status_code=201)
async def create_prospect(body: ProspectCreate,
                          db: AsyncSession = Depends(get_db),
                          user: dict = Depends(get_current_user)):
    p = Prospect(user_id=user["id"], **body.model_dump())
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


async def _get_owned(db: AsyncSession, prospect_id: str, user_id: str) -> Prospect:
    p = await db.get(Prospect, prospect_id)
    if not p or p.user_id != user_id:
        raise HTTPException(status_code=404, detail="Prospect not found")
    return p


@router.get("/{prospect_id}", response_model=ProspectOut)
async def get_prospect(prospect_id: str,
                       db: AsyncSession = Depends(get_db),
                       user: dict = Depends(get_current_user)):
    return await _get_owned(db, prospect_id, user["id"])


@router.put("/{prospect_id}", response_model=ProspectOut)
async def update_prospect(prospect_id: str, body: ProspectUpdate,
                          db: AsyncSession = Depends(get_db),
                          user: dict = Depends(get_current_user)):
    p = await _get_owned(db, prospect_id, user["id"])
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    await db.commit()
    await db.refresh(p)
    return p


@router.delete("/{prospect_id}", status_code=204)
async def delete_prospect(prospect_id: str,
                          db: AsyncSession = Depends(get_db),
                          user: dict = Depends(get_current_user)):
    p = await _get_owned(db, prospect_id, user["id"])
    await db.delete(p)
    await db.commit()
