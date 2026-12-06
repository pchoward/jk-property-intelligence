import asyncio

import httpx

from app import hartford


def lookup(rows, *, status=200, state_year=None):
    async def run():
        def handler(request):
            assert request.url.path.endswith("/FeatureServer/6/query")
            assert request.url.params["where"] == "GISParcelNumber = '246346034'"
            assert "Owner" not in request.url.params["outFields"]
            return httpx.Response(status, json={
                "features": [{"attributes": row} for row in rows],
            })

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await hartford.evidence(
                client, {"Parcel_ID": "246346034", "AYB": state_year}, "100 Pearl Street",
            )

    return asyncio.run(run())


def card(**overrides):
    return {
        "GISParcelNumber": "246346034", "StreetNumberFrom": "100", "StreetName": "PEARL ST",
        "CardNumber": 1, "YearBuilt": 1989, "GrossBuiltArea": 244899.5, "StoryHeight": "13",
        "BldgFrameType": "Fireproof", "PrimExtWall": "Glass", **overrides,
    }


def test_cards_preserve_individual_fields_and_report_year_disagreement():
    result = lookup([card(), card(CardNumber=2, StoryHeight="0")], state_year=1990)
    assert result.status == "reported"
    assert "differs" in result.warning
    assert result.value[0]["Actual year built"] == 1989
    assert result.value[0]["Gross built area (sq ft)"] == 244899.5
    assert result.value[0]["Finished area (sq ft)"] is None
    assert result.value[0]["Stories"] == 13
    assert result.value[1]["Stories"] is None


def test_municipal_situs_and_join_key_must_agree():
    for row in (card(StreetName="MAIN ST"), card(GISParcelNumber="246346035")):
        result = lookup([row])
        assert result.status == "ambiguous"
        assert result.value is None


def test_empty_and_failed_hartford_responses_are_distinct():
    assert lookup([]).status == "missing"
    assert lookup([], status=503).status == "failed"


def test_research_preserves_confirmed_statewide_evidence_during_city_outage(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.models import Evidence
    from app import providers

    selection_id = "a" * 64

    async def geocode(*args):
        return []

    async def parcels(*args):
        return [{
            "selection_id": selection_id,
            "properties": {"Parcel_ID": "246346034", "Town_Name": "Hartford", "Assessed_Total": 11200000},
        }]

    async def failed_cards(*args):
        raise ValueError("Municipal source unavailable")

    async def flood(*args):
        return Evidence(source=providers.FEMA, status="missing", value=[])

    async def imagery(*args):
        return {"scope": "Confirmed parcel vicinity"}

    monkeypatch.setattr(providers, "geocode", geocode)
    monkeypatch.setattr(providers, "parcels", parcels)
    monkeypatch.setattr(providers, "flood_evidence", flood)
    monkeypatch.setattr(providers, "imagery", imagery)
    monkeypatch.setattr(hartford, "cards", failed_cards)

    client = TestClient(app)
    address = {"address": "100 Pearl Street, Hartford, CT"}
    first = client.post("/api/research", json=address)
    assert "hartford_assessor" not in first.json()["sources"]

    response = client.post("/api/research", json={**address, "parcel": selection_id})
    assert response.status_code == 200
    sources = response.json()["sources"]
    assert sources["hartford_assessor"]["status"] == "failed"
    assert sources["assessor"]["value"]["Assessed_Total"]["value"] == 11200000
    assert sources["parcel"]["status"] == "reported"
    assert sources["imagery"]["status"] == "reported"
