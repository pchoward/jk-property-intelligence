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


UNIT_SUFFIX = re.compile(
    r"^(.+?)[, ]+((?:SUITE|STE\.?|UNIT|APT\.?|APARTMENT)(?:\s+#?\s*|\s*#\s*)|#\s*)([A-Z0-9][A-Z0-9-]*)$",
    re.I,
)


def split_unit(street):
    match = UNIT_SUFFIX.fullmatch(street or "")
    if not match:
        return street, None
    base, designator, unit = match.groups()
    kind = designator.strip(" .#").upper()
    kind = {"SUITE": "STE", "APARTMENT": "APT"}.get(kind, kind)
    return base, (kind, unit.upper())


def address_parts(address):
    match = re.fullmatch(
        r"(.+),\s*([^,]+),\s*(?:CT|Connecticut)(?:\s+(\d{5})(?:-\d{4})?)?",
        address, re.I,
    )
    if not match:
        return None, None, None
    street, town, zip_code = match.groups()
    street = street.strip()
    if "," in street and (street.count(",") != 1 or split_unit(street)[1] is None):
        return None, None, None
    return street, town.strip(), zip_code


def stable_key(*parts):
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()


def parcel_candidates(features, street, town):
    base, unit = split_unit(street)
    wanted = street_key(base)
    matched = []
    building_matches = []
    for feature in features:
        attrs = feature["properties"]
        towns = (attrs.get("Town_Name"), attrs.get("Property_City"))
        if town.upper() not in {(t or "").strip().upper() for t in towns}:
            continue
        locations = [split_unit(attrs[field]) for field in ("Location_1", "Location") if attrs.get(field)]
        matching_units = {
            location_unit for location, location_unit in locations
            if wanted in (street_key(location), street_key(location, number_last=True))
        }
        if unit is not None and matching_units - {None, unit}:
            continue
        if unit not in matching_units and matching_units != {None}:
            continue
        scope = "unit" if unit in matching_units else "building"
        parcel_id = (attrs.get("Parcel_ID") or "").strip()
        cama_key = (attrs.get("CAMA_Link") or "").strip()
        municipality = (attrs.get("Town_Name") or town).strip().upper()
        selection_id = (
            stable_key(municipality, parcel_id, cama_key, wanted, *([unit, scope] if unit else []))
            if parcel_id or cama_key else None
        )
        candidate = {**feature, "selection_id": selection_id}
        if unit is not None:
            candidate["match_scope"] = scope
        if unit in matching_units:
            matched.append(candidate)
        else:
            building_matches.append(candidate)
    matched = matched or building_matches
    counts = Counter(feature["selection_id"] for feature in matched)
    for feature in matched:
        if counts[feature["selection_id"]] > 1:
            feature["selection_id"] = None
    return matched
