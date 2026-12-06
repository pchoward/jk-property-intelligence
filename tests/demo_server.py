"""Loopback-only fixture server for Chromium checks. Never launched by the app."""
import socket

import uvicorn

from app import providers, waterbury
from app.main import app
from app.matching import parcel_candidates
from app.models import Evidence

SITUS = "101 FIXTURE STREET"
CITY = "Waterbury"
LOCAL_ID = "000000000101"


async def geocode(_client, _address):
    return []


async def parcels(_client, street, town):
    fixture = {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-73.05, 41.55], [-73.049, 41.55], [-73.05, 41.551], [-73.05, 41.55]]],
        },
        "properties": {
            "Location_1": SITUS, "Town_Name": CITY, "Property_City": CITY,
            "Link": LOCAL_ID, "CAMA_Link": "80070-" + LOCAL_ID,
            "AYB": 1980, "Living_Area": 15000, "Assessed_Total": 600000,
        },
    }
    return parcel_candidates([fixture], street, town)


async def municipal_rows(_client, _source, _id_field, record_id, _fields):
    assert record_id == LOCAL_ID
    return [{"UNIQUE_ID": LOCAL_ID, "LOCATION": SITUS, "Year_Built": 1972}]


async def flood(_client, _point, _parcel):
    return Evidence(source=providers.FEMA, status="failed", warning="Simulated provider outage.")


async def imagery(_client, _point, _parcel):
    return {"display_url": "/api/imagery?x=-73.05&y=41.55", "scope": "Confirmed parcel vicinity"}


async def unavailable_image(_client, _url):
    raise ValueError("Simulated truncated image")


if __name__ == "__main__":
    providers.geocode = geocode
    providers.parcels = parcels
    providers.flood_evidence = flood
    providers.imagery = imagery
    providers.fetch_image = unavailable_image
    waterbury.assessor_rows = municipal_rows
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        print(listener.getsockname()[1], flush=True)
        uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[listener])
