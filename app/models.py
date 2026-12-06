from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field

class Evidence(BaseModel):
    source: str
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: Literal["reported","missing","failed","ambiguous","unverified","negative"]
    value: Any = None
    warning: str | None = None

class Request(BaseModel):
    address: str = Field(min_length=8, max_length=300)
    match: int | None = Field(default=None, ge=0)
    parcel: int | None = Field(default=None, ge=0)

class Report(BaseModel):
    address: str
    sources: dict[str, Evidence] = Field(default_factory=dict)
    links: dict[str,str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
