"""Public City of Waterbury assessor attributes on confirmed parcels."""
import re

from .matching import split_unit, street_key
from .models import Evidence
from .providers import assessor_rows, positive, safe

SOURCE = "https://services5.arcgis.com/lQ8fWUjOAVyeAdVo/arcgis/rest/services/Waterbury_Parcels/FeatureServer/0"
FIELDS = "UNIQUE_ID,MBLU,LOCATION,Year_Built,Total_Living_Area,Design_Type,PRIMARY_USE,TAX_TOTAL,TAX_BLDG,APP_BLDG"


def situs_key(text):
    base, unit = split_unit(text)
    return street_key(base), unit


async def evidence(client, attrs, street):
    local_id = (attrs.get("Link") or "").strip()
    if not re.fullmatch(r"[0-9]{12}", local_id):
        return Evidence(source=SOURCE, status="missing", warning="No valid statewide local key for the Waterbury join.")
    cama_key = (attrs.get("CAMA_Link") or "").strip()
    if cama_key and cama_key != "80070-" + local_id:
        return Evidence(source=SOURCE, status="ambiguous", warning="Statewide Waterbury identifiers disagree.")

    result = await safe(SOURCE, assessor_rows(client, SOURCE, "UNIQUE_ID", local_id, FIELDS))
    if result.status != "reported":
        return result
    records = result.value
    if (
        len(records) != 1
        or records[0].get("UNIQUE_ID") != local_id
        or situs_key(records[0].get("LOCATION")) != situs_key(street)
    ):
        return Evidence(
            source=SOURCE, status="ambiguous",
            warning="The Waterbury parcel key did not resolve to one record with the expected situs.",
        )

    row = records[0]
    year = positive(row.get("Year_Built"))
    area = positive(row.get("Total_Living_Area"))
    state_year = positive(attrs.get("AYB"))
    state_area = positive(attrs.get("Living_Area"))
    differences = []
    if year is not None and state_year is not None and year != state_year:
        differences.append("year built")
    if area is not None and state_area is not None and area != state_area:
        differences.append("reported living area")
    if differences:
        result.warning = f"Waterbury and statewide records differ on {' and '.join(differences)}."

    result.value = [{
        "Municipal parcel ID": local_id,
        "Map/block/lot/unit": row.get("MBLU"),
        "Actual year built": year,
        "Reported living area (sq ft)": area,
        "Design type": (row.get("Design_Type") or "").strip() or None,
        "Primary use": row.get("PRIMARY_USE"),
        "Assessed total": positive(row.get("TAX_TOTAL"), allow_zero=True),
        "Assessed building": positive(row.get("TAX_BLDG"), allow_zero=True),
        "Appraised building": positive(row.get("APP_BLDG"), allow_zero=True),
    }]
    return result
