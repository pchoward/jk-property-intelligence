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
