import asyncio
import sqlite3
from pathlib import Path
from urllib.parse import quote_plus

import httpx
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles

from . import hartford, history, waterbury
from . import providers as p
from .matching import address_parts, split_unit, street_key
from .models import Evidence, Report, Request

app = FastAPI(title="JK Property Intelligence", lifespan=history.lifespan)
app.include_router(history.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/imagery")
async def display_imagery(
    x: float = Query(ge=-74, le=-71.5), y: float = Query(ge=40.9, le=42.1),
):
    async with httpx.AsyncClient(timeout=httpx.Timeout(3)) as client:
        try:
            async with asyncio.timeout(p.SOURCE_DEADLINE):
                image = await p.fetch_image(client, p.image_url(x, y))
        except (TimeoutError, httpx.HTTPError, ValueError) as exc:
            raise HTTPException(status_code=502, detail="CT ECO image unavailable") from exc
    return Response(image, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


def compatible_matches(matches, address, street, town, zip_code):
    def compatible(candidate):
        matched = candidate["matchedAddress"].split(",")
        components = candidate["addressComponents"]
        if street is None:
            entered = street_key(address.replace(",", " "))
            locality = matched[0] + " " + components["city"]
            return entered in {
                street_key(locality + suffix)
                for suffix in ("", " CT", " Connecticut", " CT " + components.get("zip", ""))
            }
        base, _ = split_unit(street)
        return (
            street_key(base) == street_key(matched[0])
            and components["city"].upper() == town.upper()
            and (zip_code is None or components.get("zip") == zip_code)
        )

    return [candidate for candidate in matches if compatible(candidate)]


BUILDING_FIELDS = {
    "Actual year built": "AYB",
    "Effective year built": "EYB",
    "Reported living area (sq ft)": "Living_Area",
    "Reported effective area (sq ft)": "Effective_Area",
    "Construction type": None,
    "Stories": None,
}


def assessor_evidence(attrs):
    values = {field: attrs.get(field) for field in p.FIELDS.split(",") if field not in BUILDING_FIELDS.values()}
    values.update({label: attrs.get(field) for label, field in BUILDING_FIELDS.items()})
    for label in BUILDING_FIELDS:
        if not isinstance(values[label], (int, float)) or values[label] <= 0:
            values[label] = None
    evidence = {}
    for label, value in values.items():
        missing = value is None or (isinstance(value, str) and not value.strip())
        evidence[label] = Evidence(
            source=p.CT, status="missing" if missing else "reported",
            value=None if missing else value,
        ).model_dump(mode="json")
    has_cama = any(
        evidence[field]["status"] == "reported"
        for field in ("Location_1", "Assessed_Total", "Appraised_Land", "Appraised_Building", *BUILDING_FIELDS)
    )
    return Evidence(source=p.CT, status="reported" if has_cama else "missing", value=evidence)


@app.post("/api/research", response_model=Report)
async def research(req: Request):
    address = " ".join(req.address.split())
    street, town, zip_code = address_parts(address)
    report = Report(address=address)
    q = quote_plus(address)
    report.links = {
        "Google Maps": "https://www.google.com/maps/search/?api=1&query=" + q,
        "Google Earth": "https://earth.google.com/web/search/" + q,
        "LoopNet search (external)": "https://www.google.com/search?q=" + quote_plus("site:loopnet.com " + address),
        "FEMA map": "https://msc.fema.gov/portal/home",
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(3), follow_redirects=False) as client:
        census = p.safe(p.CENSUS, p.geocode(client, address))
        candidates = None
        if street and town:
            geocode, candidates = await asyncio.gather(census, p.safe(p.CT, p.parcels(client, street, town)))
        else:
            geocode = await census
        report.sources["geocode"] = geocode
        point = None
        matches = compatible_matches(geocode.value or [], address, street, town, zip_code)
        selected_match = next((m for m in matches if m["selection_id"] == req.match), None)
        if req.match is None and len(matches) == 1:
            selected_match = matches[0]
        if selected_match is not None:
            geocode.value = selected_match
            coords = selected_match["coordinates"]
            point = (coords["x"], coords["y"])
            street = street or selected_match["matchedAddress"].split(",")[0]
            town = town or selected_match["addressComponents"]["city"]
            report.warnings.append("Census coordinates are address-range estimates.")
            if split_unit(street)[1] is not None:
                report.warnings.append("The Census match identifies the street address only. Verify the requested unit separately.")
        elif matches:
            geocode.status = "ambiguous"
            geocode.value = matches
            geocode.warning = "Choose a current Census address match to use its point."
        elif geocode.value:
            geocode.status = "unverified"
            geocode.warning = "Census returned a different street, locality, or ZIP. Its coordinates were excluded."

        parcel = None
        if street and town:
            report.links["Municipal assessor search"] = "https://www.google.com/search?q=" + quote_plus(
                town + " Connecticut assessor " + street
            )
            if candidates is None:
                candidates = await p.safe(p.CT, p.parcels(client, street, town))
            report.sources["parcel"] = candidates
            if any(feature.get("match_scope") == "building" for feature in candidates.value or []):
                report.warnings.append("The statewide candidate matches the building address only. Verify the requested unit separately.")
            parcel = next(
                (feature for feature in candidates.value or []
                 if req.parcel and feature["selection_id"] == req.parcel),
                None,
            )
            if parcel is not None:
                candidates.value = parcel
                report.sources["assessor"] = assessor_evidence(parcel["properties"])
            elif candidates.value:
                candidates.status = "ambiguous"
                candidates.warning = "Confirm a current candidate against the municipal assessor before using its attributes."
            elif candidates.status == "missing":
                candidates.warning = "No exact statewide address match. Check the municipal assessor or try its recorded situs address."
        elif point is None:
            report.warnings.append("Use Street, Municipality, CT ZIP to search statewide parcels without a Census match.")

        if point is not None or parcel is not None:
            operations = {
                "flood": p.flood_evidence(client, point, parcel),
                "imagery": p.safe(p.IMAGE, p.imagery(client, point, parcel)),
            }
            if parcel is not None:
                attrs = parcel["properties"]
                town_name = (attrs.get("Town_Name") or "").strip().upper()
                if town_name == "HARTFORD":
                    operations["hartford_assessor"] = hartford.evidence(client, attrs, street)
                elif town_name == "WATERBURY":
                    situs = split_unit(street)[0] if parcel.get("match_scope") == "building" else street
                    operations["waterbury_assessor"] = waterbury.evidence(client, attrs, situs)
            results = await asyncio.gather(*operations.values())
            report.sources.update(zip(operations, results))
    if req.save:
        db = history.path()
        if db is None:
            report.warnings.append("Research history is disabled.")
        elif parcel is None:
            report.warnings.append("Research was not saved. Confirm a current parcel first.")
        else:
            try:
                report.saved_id = await asyncio.to_thread(history.save, db, report)
            except (OSError, sqlite3.Error, ValueError):
                report.warnings.append("Research history could not save this result.")
    return report


dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
