from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.analytics import OverviewOut
from app.services.analytics import get_overview

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=OverviewOut)
async def overview(db: AsyncSession = Depends(get_db),
                   user: dict = Depends(get_current_user)):
    return await get_overview(db, user["id"])
