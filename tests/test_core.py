import asyncio
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app import providers

def test_health():
    assert TestClient(app).get("/api/health").json()=={"status":"ok"}

def test_invalid_address():
    assert TestClient(app).post("/api/research",json={"address":"x"}).status_code==422

def test_geocode_state_filter():
    async def test():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={"result":{"addressMatches":[{"addressComponents":{"state":"NY"}},{"addressComponents":{"state":"CT"}}]}}))) as c:
            assert len(await providers.geocode(c,"test"))==1
    asyncio.run(test())

def test_failure_is_not_missing():
    async def fail():
        raise ValueError("bad")
    result=asyncio.run(providers.safe("test",fail()))
    assert result.status=="failed" and result.value is None

def test_partial_and_confirmation(monkeypatch):
    async def geo(*args):
        return [{"coordinates":{"x":-72.7,"y":41.7},"matchedAddress":"TEST","addressComponents":{"state":"CT"}}]
    async def parcel(*args):
        return [{"type":"Feature","properties":{"Parcel_ID":"TEST","Assessed_Total":None},"geometry":None}]
    async def fail(*args):
        raise ValueError("test")
    monkeypatch.setattr(providers,"geocode",geo)
    monkeypatch.setattr(providers,"parcels",parcel)
    monkeypatch.setattr(providers,"flood",fail)
    monkeypatch.setattr(providers,"imagery",fail)
    c=TestClient(app)
    r=c.post("/api/research",json={"address":"TEST address"}).json()
    assert r["sources"]["parcel"]["status"]=="ambiguous"
    assert r["sources"]["flood"]["status"]=="failed"
    assert "assessor" not in r["sources"]
    r=c.post("/api/research",json={"address":"TEST address","parcel":0}).json()
    assert r["sources"]["assessor"]["value"]["Assessed_Total"]["status"]=="missing"
