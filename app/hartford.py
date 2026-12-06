"""Public Hartford CAMAGIS building cards for confirmed city parcels."""
import math

from .matching import street_key
from .models import Evidence
from .providers import get, safe, sql_literal

SOURCE = (
    "https://utility.arcgis.com/usrsvcs/servers/d6c914471d5948f0be196e6ac95e69a5"
    "/rest/services/HartfordOpenDataTables/FeatureServer/6"
)
FIELDS = (
    "GISParcelNumber,CardNumber,StreetNumberFrom,StreetName,YearBuilt,"
    "GrossBuiltArea,TotFinishdArea,StoryHeight,BldgFrameType,PrimExtWall"
)


def positive(value):
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return int(number) if number.is_integer() else number


async def cards(client, parcel_id):
    data = await get(client, SOURCE + "/query", {
        "f": "json", "where": "GISParcelNumber = " + sql_literal(parcel_id),
        "outFields": FIELDS, "returnGeometry": "false",
    })
    if data.get("exceededTransferLimit"):
        raise ValueError("Hartford card results truncated")
    return [feature["attributes"] for feature in data["features"]]


async def evidence(client, attrs, street):
    parcel_id = (attrs.get("Parcel_ID") or "").strip()
    if not parcel_id:
        return Evidence(source=SOURCE, status="missing", warning="No statewide parcel ID for the Hartford join.")
    result = await safe(SOURCE, cards(client, parcel_id))
    if result.status != "reported":
        return result
    records = result.value
    for row in records:
        situs = " ".join((row.get("StreetNumberFrom") or "", row.get("StreetName") or "")).strip()
        if row.get("GISParcelNumber") != parcel_id or street_key(situs) != street_key(street):
            return Evidence(
                source=SOURCE, status="ambiguous",
                warning="At least one Hartford card has a different parcel ID or situs. Check the municipal record.",
            )
    result.value = [
        {
            "Card number": row.get("CardNumber"),
            "Actual year built": positive(row.get("YearBuilt")),
            "Gross built area (sq ft)": positive(row.get("GrossBuiltArea")),
            "Finished area (sq ft)": positive(row.get("TotFinishdArea")),
            "Stories": positive(row.get("StoryHeight")),
            "Frame type": (row.get("BldgFrameType") or "").strip() or None,
            "Primary exterior wall": (row.get("PrimExtWall") or "").strip() or None,
        }
        for row in records
    ]
    state_year = positive(attrs.get("AYB"))
    card_years = {card["Actual year built"] for card in result.value} - {None}
    if state_year is not None and card_years - {state_year}:
        result.warning = "Hartford card year built differs from the statewide year built. Review each card."
    return result
