import asyncio
import json
from urllib.parse import parse_qs

import httpx
from fastapi.testclient import TestClient

from app import providers
from app.main import app
from app.matching import parcel_candidates

ADDRESS = "100 West Putnam Avenue, Greenwich, CT 06830"
RING = [[-73.63, 41.02], [-73.62, 41.02], [-73.62, 41.03], [-73.63, 41.02]]


def run(operation, handler):
    async def test():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await operation(client)
    return asyncio.run(test())


def census_match(street="100 W PUTNAM AVE", state="CT", x=-73.62):
    return {
        "matchedAddress": f"{street}, GREENWICH, {state}, 06830",
        "coordinates": {"x": x, "y": 41.02},
        "addressComponents": {"city": "GREENWICH", "state": state, "zip": "06830"},
    }


def feature(link="33620-01-1914/S", street="WEST PUTNAM AVENUE 0100"):
    return {
        "type": "Feature",
        "properties": {
            "Town_Name": "Greenwhich", "Property_City": "Greenwich", "Location_1": street,
            "CAMA_Link": link, "Parcel_ID": None, "Assessed_Total": 0, "Assessed_Building": None,
            "AYB": 1970, "EYB": 0, "Living_Area": 229472,
        },
        "geometry": {"type": "Polygon", "coordinates": [RING]},
    }


def test_health():
    assert TestClient(app).get("/api/health").json() == {"status": "ok"}


def test_invalid_address_and_legacy_index():
    client = TestClient(app)
    assert client.post("/api/research", json={"address": "x"}).status_code == 422
    assert client.post("/api/research", json={"address": ADDRESS, "parcel": 0}).status_code == 422


def test_geocode_filters_state_and_deduplicates_matches():
    payload = {"result": {"addressMatches": [census_match(), census_match(state="NY"), census_match()]}}
    items = run(lambda c: providers.geocode(c, ADDRESS), lambda _: httpx.Response(200, json=payload))
    assert len(items) == 1
    assert items[0]["matchedAddress"].endswith("CT, 06830")
    assert len(items[0]["selection_id"]) == 64


def test_parcel_address_query_checks_exact_street_and_municipality():
    def handler(request):
        q = request.url.params
        assert q["f"] == "geojson" and q["outSR"] == "4326"
        assert "Property_City" in q["where"] and "TRIM(" not in q["where"]
        assert "Owner" not in q["outFields"]
        wrong_town = feature()
        wrong_town["properties"].update(Town_Name="Other", Property_City="Other")
        return httpx.Response(200, json={
            "type": "FeatureCollection",
            "features": [feature(), feature(street="EAST PUTNAM AVENUE 0100"), wrong_town],
        })

    candidates = run(lambda c: providers.parcels(c, "100 W Putnam Ave", "Greenwich"), handler)
    assert len(candidates) == 1
    assert candidates[0]["selection_id"]


def test_truncated_parcel_data_fails_closed():
    def handler(_):
        return httpx.Response(200, json={"features": [feature()], "properties": {"exceededTransferLimit": True}})

    result = run(
        lambda c: providers.safe(providers.CT, providers.parcels(c, "100 W Putnam Ave", "Greenwich")), handler,
    )
    assert result.status == "failed"


def test_duplicate_stable_parcel_ids_cannot_be_confirmed():
    candidates = parcel_candidates([feature(), feature(), feature(None)], "100 W Putnam Ave", "Greenwich")
    assert len(candidates) == 3
    assert all(candidate["selection_id"] is None for candidate in candidates)


def test_geocode_mismatch_and_partial_results_with_stable_parcel_selection(monkeypatch):
    rows = [feature(), feature("33620-OTHER")]

    async def geo(*args):
        return [{**census_match("100 PUTNAM GREEN"), "selection_id": "a" * 64}]

    async def parcel(_client, street, town):
        return parcel_candidates(rows, street, town)

    async def flood(_client, point, selected):
        assert point is None and selected["properties"]["CAMA_Link"] == "33620-01-1914/S"
        return await providers.safe(providers.FEMA, fail())

    async def fail(*args):
        raise ValueError("test")

    async def imagery(_client, point, selected):
        assert point is None and selected is not None
        return {"url": "https://example.com/image", "scope": "Confirmed parcel vicinity"}

    monkeypatch.setattr(providers, "geocode", geo)
    monkeypatch.setattr(providers, "parcels", parcel)
    monkeypatch.setattr(providers, "flood_evidence", flood)
    monkeypatch.setattr(providers, "imagery", imagery)
    client = TestClient(app)
    first = client.post("/api/research", json={"address": ADDRESS}).json()["sources"]
    assert first["geocode"]["status"] == "unverified"
    assert first["parcel"]["status"] == "ambiguous"
    assert "assessor" not in first and "imagery" not in first

    selected_id = first["parcel"]["value"][0]["selection_id"]
    rows.reverse()
    result = client.post("/api/research", json={"address": ADDRESS, "parcel": selected_id}).json()["sources"]
    assert result["flood"]["status"] == "failed"
    assert result["imagery"]["status"] == "reported"
    values = result["assessor"]["value"]
    assert values["Assessed_Building"]["status"] == "missing"
    assert values["Assessed_Total"]["value"] == 0
    assert values["Actual year built"]["value"] == 1970
    assert values["Effective year built"]["status"] == "missing"
    assert values["Reported living area (sq ft)"]["value"] == 229472
    assert values["Construction type"]["status"] == values["Stories"]["status"] == "missing"

    rows.pop()
    stale = client.post("/api/research", json={"address": ADDRESS, "parcel": selected_id}).json()["sources"]
    assert stale["parcel"]["status"] == "ambiguous"
    assert "assessor" not in stale


def test_flood_fallback_uses_polygon_and_labels_empty_snapshot():
    def handler(request):
        assert request.method == "POST"
        query = {key: values[0] for key, values in parse_qs(request.content.decode()).items()}
        assert query["geometryType"] == "esriGeometryPolygon"
        assert json.loads(query["geometry"])["rings"] == [RING[::-1]]
        if request.url.host == "hazards.fema.gov":
            return httpx.Response(503)
        assert request.url.host == "services5.arcgis.com"
        return httpx.Response(200, json={"features": []})

    result = run(lambda c: providers.flood_evidence(c, None, feature()), handler)
    assert result.status == "missing" and result.source == providers.FEMA_MIRROR
    assert "Confirmed parcel polygon" in result.warning and "does not establish" in result.warning


def test_imagery_requires_jpeg_payload():
    for content, status in [(b"\xff\xd8\xffrest", "reported"), (b'{"error":{}}', "failed")]:
        def handler(request):
            assert request.url.path.endswith("/exportImage")
            assert request.url.params["f"] == "image"
            return httpx.Response(200, headers={"Content-Type": "image/jpeg"}, content=content)

        result = run(lambda c: providers.safe(providers.IMAGE, providers.imagery(c, None, feature())), handler)
        assert result.status == status


def test_display_imagery_has_a_fixed_upstream_and_does_not_cache(monkeypatch):
    jpeg = b"\xff\xd8\xffexample"

    async def fetch(_client, url, *, read_body):
        assert url.startswith(providers.IMAGE + "/exportImage?")
        assert read_body
        return jpeg

    monkeypatch.setattr(providers, "fetch_image", fetch)
    client = TestClient(app)
    response = client.get("/api/imagery", params={"x": -73.62, "y": 41.02})
    assert response.status_code == 200 and response.content == jpeg
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/imagery", params={"x": 0, "y": 41.02}).status_code == 422


def test_esri_geometry_preserves_clockwise_shell_and_orients_hole():
    clockwise = RING[::-1]
    assert providers.esri_ring(clockwise, exterior=True) == clockwise
    assert providers.esri_ring(clockwise, exterior=False) == RING
