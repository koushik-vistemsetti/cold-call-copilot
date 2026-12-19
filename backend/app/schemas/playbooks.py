from datetime import datetime

from pydantic import BaseModel, Field


class PlaybookCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    kind: str = Field(default="pitch", pattern="^(pitch|objection)$")
    content: str = ""
    is_active: bool = True


class PlaybookUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    kind: str | None = Field(default=None, pattern="^(pitch|objection)$")
    content: str | None = None
    is_active: bool | None = None


class PlaybookOut(BaseModel):
    id: str
    name: str
    kind: str
    content: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
