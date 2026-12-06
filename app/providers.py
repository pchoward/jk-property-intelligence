import asyncio
import json
import math
from urllib.parse import urlencode

import httpx

from .matching import parcel_candidates, split_unit, stable_key, street_key
from .models import Evidence

CENSUS = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
CT = "https://services3.arcgis.com/3FL1kr7L4LvwA2Kb/ArcGIS/rest/services/Connecticut_CAMA_and_Parcel_Layer/FeatureServer/0"
FEMA = "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
FEMA_MIRROR = "https://services5.arcgis.com/7weheFjxuNkGGiZi/arcgis/rest/services/USA_Flood_Hazard_Areas_view/FeatureServer/0"
IMAGE = "https://cteco.uconn.edu/ctraster/rest/services/images/Ortho_2023/ImageServer"
FIELDS = (
    "Parcel_ID,Town_Name,Location,Location_1,Property_City,Property_Zip,Link,CAMA_Link,"
    "Parcel_Collection_Year,CAMA_Collection_Year,Assessed_Total,Assessed_Land,Assessed_Building,"
    "Appraised_Land,Appraised_Building,Valuation_Year,Land_Acres,Zone,State_Use_Description,"
    "AYB,EYB,Living_Area,Effective_Area"
)


SOURCE_DEADLINE = 8
RETRYABLE_STATUS = {500, 502, 503, 504}


async def get(client, url, params, *, form=False):
    for attempt in range(2):
        try:
            response = await client.post(url, data=params) if form else await client.get(url, params=params)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if attempt or exc.response.status_code not in RETRYABLE_STATUS or "Retry-After" in exc.response.headers:
                raise
        except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
            if attempt:
                raise
        else:
            data = response.json()
            if not isinstance(data, dict) or "error" in data:
                raise ValueError("Provider returned an error")
            return data
        await asyncio.sleep(.3)


async def geocode(client, address):
    data = await get(client, CENSUS, {
        "address": address, "benchmark": "Public_AR_Current", "format": "json",
    })
    matches = {}
    for candidate in data["result"]["addressMatches"]:
        if candidate["addressComponents"]["state"] != "CT":
            continue
        point = candidate["coordinates"]
        if not all(
            isinstance(point[axis], (int, float)) and math.isfinite(point[axis])
            and abs(point[axis]) <= limit for axis, limit in (("x", 180), ("y", 90))
        ):
            raise ValueError("Invalid coordinates")
        key = stable_key(candidate["matchedAddress"], point["x"], point["y"], candidate.get("tigerLine"))
        matches[key] = {**candidate, "selection_id": key}
    return list(matches.values())


def sql_literal(value):
    return "'" + value.replace("'", "''") + "'"


def positive(value, *, allow_zero=False):
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    if not math.isfinite(number) or number < 0 or (number == 0 and not allow_zero):
        return None
    return int(number) if number.is_integer() else number


async def assessor_rows(client, source, id_field, record_id, fields):
    data = await get(client, source + "/query", {
        "f": "json", "where": f"{id_field} = {sql_literal(record_id)}",
        "outFields": fields, "returnGeometry": "false",
    })
    if data.get("exceededTransferLimit"):
        raise ValueError("Municipal assessor results truncated")
    return [feature["attributes"] for feature in data["features"]]


async def parcels(client, street, town):
    tokens = street_key(split_unit(street)[0])
    if len(tokens) < 2 or not tokens[0].isdigit():
        return []
    number = tokens[0]
    # Shortlist by municipality and house number in either source order.
    # The local comparison checks the complete street, including direction.
    town_filter = sql_literal(town.upper())
    cities = f"(UPPER(Town_Name) = {town_filter} OR UPPER(Property_City) = {town_filter})"
    street_word = max((token for token in tokens[1:-1] if token.isalnum()), key=len, default="")
    words = (
        f"(UPPER(Location) LIKE '%{street_word}%' OR UPPER(Location_1) LIKE '%{street_word}%')"
        if street_word else "1=1"
    )
    clauses = [
        f"{field} LIKE '{pattern}'"
        for field in ("Location", "Location_1")
        for pattern in (f"%{number} %", f"% {number}%", f"% 0%{number}%")
    ]
    data = await get(client, CT + "/query", {
        "f": "geojson", "where": f"{cities} AND {words} AND ({' OR '.join(clauses)})",
        "outSR": 4326, "outFields": FIELDS, "returnGeometry": "true",
        "resultRecordCount": 1000,
    })
    if data.get("exceededTransferLimit") or data.get("properties", {}).get("exceededTransferLimit"):
        raise ValueError("Parcel result truncated")
    return parcel_candidates(data["features"], street, town)


def parcel_polygons(feature):
    geometry = feature["geometry"]
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"]]
    if geometry["type"] == "MultiPolygon":
        return geometry["coordinates"]
    raise ValueError("Unsupported parcel geometry")


def esri_ring(ring, *, exterior):
    # ArcGIS GeoJSON can arrive with clockwise exterior rings. Use the
    # GeoJSON ring position to enforce Esri's winding for shells and holes.
    x, y = ring[0][:2]
    signed_area = math.fsum(
        (a[0] - x) * (b[1] - y) - (b[0] - x) * (a[1] - y)
        for a, b in zip(ring, ring[1:])
    )
    if signed_area == 0:
        raise ValueError("Degenerate parcel ring")
    return ring if (signed_area < 0) == exterior else ring[::-1]


def parcel_center(feature):
    points = [point for polygon in parcel_polygons(feature) for ring in polygon for point in ring]
    xs, ys = zip(*[point[:2] for point in points])
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


async def flood(client, endpoint, point, parcel):
    if parcel is not None:
        rings = [
            esri_ring(ring, exterior=index == 0)
            for polygon in parcel_polygons(parcel)
            for index, ring in enumerate(polygon)
        ]
        geometry = json.dumps({"rings": rings}, separators=(",", ":"))
        geometry_type = "esriGeometryPolygon"
    else:
        geometry = f"{point[0]},{point[1]}"
        geometry_type = "esriGeometryPoint"
    data = await get(client, endpoint + "/query", {
        "f": "json", "where": "1=1", "geometry": geometry,
        "geometryType": geometry_type, "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "FLD_ZONE,ZONE_SUBTY,SFHA_TF,DFIRM_ID,FLD_AR_ID",
        "returnGeometry": "false",
    }, form=parcel is not None)
    if data.get("exceededTransferLimit"):
        raise ValueError("Flood result truncated")
    return [feature["attributes"] for feature in data["features"]]


async def flood_evidence(client, point, parcel):
    evidence = await safe(FEMA, flood(client, FEMA, point, parcel))
    scope = "Confirmed parcel polygon." if parcel is not None else "Approximate Census point only."
    if evidence.status == "failed":
        mirror = await safe(FEMA_MIRROR, flood(client, FEMA_MIRROR, point, parcel))
        if mirror.status != "failed":
            suffix = " No returned polygon does not establish absence of flood risk." if mirror.status == "missing" else ""
            mirror.warning = f"{scope} Direct FEMA request failed. Esri’s FEMA-derived layer omits some mapped categories.{suffix}"
            return mirror
        evidence.warning = f"{scope} Direct FEMA and Esri fallback requests failed."
    elif evidence.status == "missing":
        evidence.warning = f"{scope} No returned polygon does not establish absence of flood risk."
    else:
        evidence.warning = scope
    return evidence


def image_url(x, y):
    params = {
        "bbox": f"{x-.002},{y-.0015},{x+.002},{y+.0015}",
        "bboxSR": 4326, "imageSR": 4326, "size": "900,675", "format": "jpg", "f": "image",
    }
    return IMAGE + "/exportImage?" + urlencode(params)


async def fetch_image(client, url):
    async with client.stream("GET", url) as response:
        response.raise_for_status()
        if response.headers.get("content-type", "").split(";")[0].strip().lower() != "image/jpeg":
            raise ValueError("CT ECO did not return a JPEG")
        image = bytearray()
        async for chunk in response.aiter_bytes():
            image.extend(chunk)
            if len(image) > 4 * 1024 * 1024:
                raise ValueError("CT ECO image exceeded size limit")
            if len(image) >= 3 and image[:3] != b"\xff\xd8\xff":
                raise ValueError("CT ECO did not return a JPEG")
        # Some valid CT ECO exports include bytes after the JPEG end marker.
        if image.rfind(b"\xff\xd9") < 3:
            raise ValueError("CT ECO returned an incomplete JPEG")
        return bytes(image)


async def imagery(client, point, parcel):
    x, y = parcel_center(parcel) if parcel is not None else point
    url = image_url(x, y)
    await fetch_image(client, url)
    return {
        "url": url, "display_url": "/api/imagery?" + urlencode({"x": x, "y": y}), "vintage": "Spring 2023", "attribution": "CT ECO / UConn / CT DEEP",
        "scope": "Confirmed parcel vicinity" if parcel is not None else "Approximate Census point vicinity",
    }


async def safe(source, operation, *, deadline=None):
    try:
        async with asyncio.timeout(SOURCE_DEADLINE if deadline is None else deadline):
            value = await operation
        return Evidence(source=source, status="reported" if value else "missing", value=value)
    except (TimeoutError, httpx.TimeoutException):
        return Evidence(source=source, status="failed", warning="Provider timed out.")
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        warning = "Provider request or response failed"
        if isinstance(exc, httpx.HTTPStatusError):
            warning += f" (HTTP {exc.response.status_code})"
        return Evidence(source=source, status="failed", warning=warning)
