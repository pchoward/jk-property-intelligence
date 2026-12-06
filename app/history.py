"""Opt-in, local storage for confirmed public research metadata."""
import asyncio
import logging
import os
import sqlite3
from contextlib import asynccontextmanager, closing, suppress
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from .models import Report
from .providers import FIELDS

RETENTION = timedelta(days=30)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/history")
PUBLIC_SOURCES = {"geocode", "parcel", "assessor", "hartford_assessor", "waterbury_assessor", "flood", "imagery"}


class Summary(BaseModel):
    id: UUID
    address: str
    saved_at: datetime
    expires_at: datetime


class Listing(BaseModel):
    enabled: bool
    entries: list[Summary] = Field(default_factory=list)


def path():
    configured = os.getenv("JK_HISTORY_DB")
    return Path(configured) if configured else None


def connect(db):
    # SQLite does not accept a creation mode. Precreate the file privately.
    os.close(os.open(db, os.O_CREAT | os.O_WRONLY, 0o600))
    connection = sqlite3.connect(db, timeout=2)
    connection.row_factory = sqlite3.Row
    return connection


def prepare(connection, now):
    connection.execute("PRAGMA secure_delete = ON")
    connection.execute("""
        CREATE TABLE IF NOT EXISTS research (
            id TEXT PRIMARY KEY,
            address TEXT NOT NULL,
            saved_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            report TEXT NOT NULL
        )
    """)
    connection.execute("DELETE FROM research WHERE expires_at <= ?", (now.isoformat(),))


def purge(db):
    if db.is_file():
        with closing(connect(db)) as connection, connection:
            prepare(connection, datetime.now(timezone.utc))


async def retention_loop(db):
    while True:
        try:
            await asyncio.to_thread(purge, db)
        except (OSError, sqlite3.Error):
            logger.warning("Could not purge expired research history")
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(_app):
    db = path()
    task = asyncio.create_task(retention_loop(db)) if db is not None else None
    try:
        yield
    finally:
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


def save(db, report):
    # Called only with a freshly generated server report and confirmed parcel.
    parcel = report.sources["parcel"].value
    properties = parcel["properties"]
    situs = properties.get("Location_1") or properties.get("Location")
    town = properties.get("Property_City") or properties.get("Town_Name")
    if not situs or not town:
        raise ValueError("A recorded situs and municipality are required")

    snapshot = Report(
        address=f"{situs.strip()}, {town.strip()}, CT",
        warnings=list(report.warnings),
        sources={key: source.model_copy() for key, source in report.sources.items() if key in PUBLIC_SOURCES},
    )
    snapshot.sources["parcel"].value = {
        "properties": {field: properties[field] for field in FIELDS.split(",") if field in properties},
    }
    if "geocode" in snapshot.sources:
        geocode = snapshot.sources["geocode"]
        geocode.value = (
            {field: geocode.value[field] for field in ("matchedAddress", "coordinates")}
            if geocode.status == "reported" else None
        )
    if "imagery" in snapshot.sources:
        image = snapshot.sources["imagery"]
        image.value = None
        image.warning = "Image data and delivery URLs are excluded from saved research."

    id_ = uuid4()
    now = datetime.now(timezone.utc)
    with closing(connect(db)) as connection, connection:
        prepare(connection, now)
        connection.execute(
            "INSERT INTO research VALUES (?, ?, ?, ?, ?)",
            (str(id_), snapshot.address, now.isoformat(), (now + RETENTION).isoformat(), snapshot.model_dump_json()),
        )
    return id_


@router.get("", response_model=Listing)
def list_history(response: Response):
    response.headers["Cache-Control"] = "no-store"
    db = path()
    if db is None:
        return Listing(enabled=False)
    try:
        with closing(connect(db)) as connection, connection:
            prepare(connection, datetime.now(timezone.utc))
            rows = connection.execute("SELECT id, address, saved_at, expires_at FROM research ORDER BY saved_at DESC").fetchall()
    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(503, "Research history unavailable") from exc
    return Listing(enabled=True, entries=[Summary(**dict(row)) for row in rows])


@router.get("/{id_}", response_model=Report)
def read_history(id_: UUID, response: Response):
    response.headers["Cache-Control"] = "no-store"
    db = path()
    if db is None:
        raise HTTPException(404, "Research not found")
    try:
        with closing(connect(db)) as connection, connection:
            prepare(connection, datetime.now(timezone.utc))
            row = connection.execute("SELECT report FROM research WHERE id = ?", (str(id_),)).fetchone()
    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(503, "Research history unavailable") from exc
    if row is None:
        raise HTTPException(404, "Research not found")
    report = Report.model_validate_json(row["report"])
    report.saved_id = id_
    return report


@router.delete("/{id_}", status_code=204)
def delete_history(id_: UUID):
    db = path()
    if db is None:
        raise HTTPException(404, "Research not found")
    try:
        with closing(connect(db)) as connection, connection:
            prepare(connection, datetime.now(timezone.utc))
            removed = connection.execute("DELETE FROM research WHERE id = ?", (str(id_),)).rowcount
    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(503, "Research history unavailable") from exc
    if not removed:
        raise HTTPException(404, "Research not found")
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
