from datetime import datetime, timezone
from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, Field

class Evidence(BaseModel):
    source: str
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: Literal["reported","missing","failed","ambiguous","unverified","negative"]
    value: Any = None
    warning: str | None = None

class Request(BaseModel):
    address: str = Field(min_length=8, max_length=300)
    match: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    parcel: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    save: bool = False

class Report(BaseModel):
    address: str
    saved_id: UUID | None = None
    sources: dict[str, Evidence] = Field(default_factory=dict)
    links: dict[str,str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
