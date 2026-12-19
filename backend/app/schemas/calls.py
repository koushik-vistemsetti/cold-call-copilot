from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.prospects import ProspectOut


class CallCreate(BaseModel):
    prospect_id: str


class CallOut(BaseModel):
    id: str
    prospect_id: str
    prospect: ProspectOut | None = None
    status: str
    started_at: datetime
    ended_at: datetime | None
    outcome: str | None
    duration_seconds: int = 0

    model_config = {"from_attributes": True}


class CallEnd(BaseModel):
    outcome: str | None = Field(default=None, max_length=50)


class TranscriptSegmentIn(BaseModel):
    speaker: Literal["rep", "prospect"]
    text: str = Field(min_length=1, max_length=5000)
    client_seq: int | None = None
    idempotency_key: str | None = None


class TranscriptSegmentOut(BaseModel):
    id: str
    call_id: str
    seq: int
    speaker: str
    text: str
    created_at: datetime

    model_config = {"from_attributes": True}


class InsightOut(BaseModel):
    id: str | None = None
    objection: str | None = None
    suggested_responses: list[str] = []
    talking_point: str = ""
    sentiment: Literal["positive", "neutral", "negative"] = "neutral"
    confidence: float = 0.0
    latency_ms: float = 0.0
    tokens: int = 0


class InsightRequest(BaseModel):
    window: int = Field(default=0, ge=0, description="number of trailing segments; 0 = server default")


class SummaryUpdate(BaseModel):
    summary: str | None = None
    key_objections: list[str] | None = None
    outcome: str | None = None
    next_steps: list[str] | None = None
    follow_up_email: str | None = None


class SummaryOut(BaseModel):
    id: str | None = None
    call_id: str
    summary: str = ""
    key_objections: list[str] = []
    outcome: str = ""
    next_steps: list[str] = []
    follow_up_email: str = ""
    editable: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}
