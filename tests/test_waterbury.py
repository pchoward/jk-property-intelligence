import asyncio

import httpx

from app import waterbury

ID = "022205630004"
STATE = {"Link": ID, "CAMA_Link": "80070-" + ID, "AYB": 1980, "Living_Area": 1062}
RECORD = {
    "UNIQUE_ID": ID, "LOCATION": "835 WOLCOTT ST", "Year_Built": 1972,
    "Total_Living_Area": 0, "TAX_TOTAL": "2636690", "TAX_BLDG": "0",
}


def lookup(records, attrs=STATE, *, limited=False):
    def handler(request):
        assert request.url.params["where"] == f"UNIQUE_ID = '{ID}'"
        assert "OWNER" not in request.url.params["outFields"]
        return httpx.Response(200, json={
            "features": [{"attributes": row} for row in records],
            "exceededTransferLimit": limited,
        })

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await waterbury.evidence(client, attrs, "835 Wolcott Street")
    return asyncio.run(run())


def test_returns_city_fields_with_year_conflict_and_unavailable_area():
    result = lookup([RECORD])
    assert result.status == "reported"
    assert "year built" in result.warning
    assert "living area" not in result.warning
    row, = result.value
    assert row["Actual year built"] == 1972
    assert row["Reported living area (sq ft)"] is None
    assert row["Assessed total"] == 2636690
    assert row["Assessed building"] == 0


def test_duplicate_wrong_situs_and_disagreeing_keys_are_ambiguous():
    for result in (
        lookup([RECORD, RECORD]),
        lookup([{**RECORD, "LOCATION": "835 MAIN ST"}]),
        lookup([RECORD], {**STATE, "CAMA_Link": "80070-012345678901"}),
    ):
        assert result.status == "ambiguous"
        assert result.value is None


def test_missing_city_record_and_truncation_are_distinct():
    assert lookup([]).status == "missing"
    assert lookup([RECORD], limited=True).status == "failed"
