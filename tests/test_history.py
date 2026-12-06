import sqlite3
from contextlib import closing

from fastapi.testclient import TestClient

from app import providers
from app.main import app
from app.models import Evidence

ADDRESS = "850 Main Street, Bridgeport, CT 06604"
SELECTION = "b" * 64


def install_providers(monkeypatch):
    async def geocode(*_args):
        return []

    async def parcels(*_args):
        return [{
            "selection_id": SELECTION,
            "geometry": {"type": "Polygon", "coordinates": []},
            "properties": {
                "Location_1": "850 MAIN ST", "Town_Name": "Bridgeport",
                "Parcel_ID": "939-1K", "Assessed_Total": 40142600, "Owner": "unexpected",
            },
        }]

    async def flood(*_args):
        return Evidence(source=providers.FEMA, status="failed", warning="Provider timed out.")

    async def imagery(*_args):
        return {"display_url": "/api/imagery?x=-73&y=41", "url": "https://example.com/image"}

    monkeypatch.setattr(providers, "geocode", geocode)
    monkeypatch.setattr(providers, "parcels", parcels)
    monkeypatch.setattr(providers, "flood_evidence", flood)
    monkeypatch.setattr(providers, "imagery", imagery)


def test_history_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("JK_HISTORY_DB", raising=False)
    client = TestClient(app)
    assert client.get("/api/history").json() == {"enabled": False, "entries": []}


def test_only_explicitly_saved_confirmed_records_are_persisted(monkeypatch, tmp_path):
    db = tmp_path / "history.sqlite3"
    monkeypatch.setenv("JK_HISTORY_DB", str(db))
    install_providers(monkeypatch)
    with TestClient(app) as client:
        request = {"address": ADDRESS, "parcel": SELECTION}
        assert client.post("/api/research", json=request).json()["saved_id"] is None
        invalid = client.post("/api/research", json={**request, "parcel": "a" * 64, "save": True})
        assert invalid.json()["saved_id"] is None
        assert client.get("/api/history").json()["entries"] == []

        saved = client.post("/api/research", json={**request, "save": True}).json()
        id_ = saved["saved_id"]
        assert id_
        rows = client.get("/api/history").json()["entries"]
        assert len(rows) == 1 and rows[0]["id"] == id_
        archived = client.get(f"/api/history/{id_}")
        assert archived.headers["cache-control"] == "no-store"
        data = archived.json()
        assert data["address"] == "850 MAIN ST, Bridgeport, CT"
        assert not data["links"]
        assert data["sources"]["flood"] == saved["sources"]["flood"]
        assert data["sources"]["imagery"]["value"] is None
        assert "example.com/image" not in archived.text
        assert "unexpected" not in archived.text
        assert "geometry" not in data["sources"]["parcel"]["value"]
        assert client.delete(f"/api/history/{id_}").status_code == 204
        assert client.get(f"/api/history/{id_}").status_code == 404


def test_expired_records_are_removed_and_storage_errors_preserve_live_report(monkeypatch, tmp_path):
    db = tmp_path / "history.sqlite3"
    monkeypatch.setenv("JK_HISTORY_DB", str(db))
    install_providers(monkeypatch)
    client = TestClient(app)
    request = {"address": ADDRESS, "parcel": SELECTION, "save": True}
    id_ = client.post("/api/research", json=request).json()["saved_id"]
    with closing(sqlite3.connect(db)) as connection, connection:
        connection.execute("UPDATE research SET expires_at = '2000-01-01T00:00:00+00:00'")
    assert client.get(f"/api/history/{id_}").status_code == 404
    with closing(sqlite3.connect(db)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM research").fetchone() == (0,)

    monkeypatch.setenv("JK_HISTORY_DB", str(tmp_path / "missing" / "history.sqlite3"))
    report = client.post("/api/research", json=request).json()
    assert report["saved_id"] is None
    assert report["sources"]["assessor"]["value"]["Assessed_Total"]["value"] == 40142600
    assert "Research history could not save this result." in report["warnings"]
