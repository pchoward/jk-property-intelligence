"""Conservative street matching and stable selection keys."""
import hashlib
import json
import re
from collections import Counter

ABBREVIATIONS = {
    "AVENUE": "AVE", "BOULEVARD": "BLVD", "COURT": "CT", "DRIVE": "DR",
    "HIGHWAY": "HWY", "LANE": "LN", "PLACE": "PL", "PLAZA": "PLZ",
    "ROAD": "RD", "STREET": "ST", "TERRACE": "TER", "TURNPIKE": "TPKE",
    "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
}


def street_key(text, *, number_last=False):
    tokens = re.findall(r"[A-Z0-9]+|\S", (text or "").upper().replace(".", ""))
    if number_last and tokens and tokens[-1].isdigit():
        tokens.insert(0, tokens.pop())
    return tuple(
        str(int(token)) if i == 0 and token.isdigit() else ABBREVIATIONS.get(token, token)
        for i, token in enumerate(tokens)
    )


def address_parts(address):
    match = re.fullmatch(r"([^,]+),\s*([^,]+),\s*(?:CT|Connecticut)(?:\s+\d{5}(?:-\d{4})?)?", address, re.I)
    return tuple(part.strip() for part in match.groups()) if match else (None, None)


def stable_key(*parts):
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()


def parcel_candidates(features, street, town):
    wanted = street_key(street)
    matched = []
    for feature in features:
        attrs = feature["properties"]
        towns = (attrs.get("Town_Name"), attrs.get("Property_City"))
        if town.upper() not in {(t or "").strip().upper() for t in towns}:
            continue
        locations = (attrs.get("Location_1"), attrs.get("Location"))
        if not any(
            wanted in (street_key(location), street_key(location, number_last=True))
            for location in locations if location
        ):
            continue
        parcel_id = (attrs.get("Parcel_ID") or "").strip()
        cama_key = (attrs.get("CAMA_Link") or "").strip()
        municipality = (attrs.get("Town_Name") or town).strip().upper()
        selection_id = (
            stable_key(municipality, parcel_id, cama_key, wanted)
            if parcel_id or cama_key else None
        )
        matched.append({**feature, "selection_id": selection_id})
    counts = Counter(feature["selection_id"] for feature in matched)
    for feature in matched:
        if counts[feature["selection_id"]] > 1:
            feature["selection_id"] = None
    return matched
