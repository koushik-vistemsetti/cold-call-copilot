from datetime import datetime

from pydantic import BaseModel, Field


class ProspectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    company: str = ""
    role: str = ""
    phone: str = ""
    email: str = ""
    notes: str = ""
    status: str = Field(default="new", pattern="^(new|contacted|follow-up|closed)$")


class ProspectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    company: str | None = None
    role: str | None = None
    phone: str | None = None
    email: str | None = None
    notes: str | None = None
    status: str | None = Field(default=None, pattern="^(new|contacted|follow-up|closed)$")


class ProspectOut(BaseModel):
    id: str
    name: str
    company: str
    role: str
    phone: str
    email: str
    notes: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class Page(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
