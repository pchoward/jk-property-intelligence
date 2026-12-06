from app.main import compatible_matches
from app.matching import address_parts, parcel_candidates, split_unit


def feature(parcel_id, street, alternate=None):
    return {"properties": {
        "Parcel_ID": parcel_id, "Town_Name": "Stamford",
        "Location_1": street, "Location": alternate,
    }}


def test_unit_parsing_keeps_explicit_unit_and_zip():
    street, city, zip_code = address_parts("300 Atlantic St, Ste. #100, Stamford, CT 06901-1234")
    assert (city, zip_code) == ("Stamford", "06901")
    assert split_unit(street) == ("300 Atlantic St", ("STE", "100"))
    assert split_unit("300 Atlantic United") == ("300 Atlantic United", None)


def test_exact_unit_precedes_building_and_wrong_unit_is_excluded():
    base = feature("A", "300 ATLANTIC STREET")
    wrong = feature("B", "300 ATLANTIC ST STE 200", "300 ATLANTIC STREET")
    exact = feature("C", "300 ATLANTIC ST STE 100")
    query = "300 Atlantic Street Suite 100"
    candidate, = parcel_candidates([base, wrong], query, "Stamford")
    assert candidate["properties"]["Parcel_ID"] == "A"
    assert candidate["match_scope"] == "building"

    selected, = parcel_candidates([base, wrong, exact], query, "Stamford")
    assert selected["properties"]["Parcel_ID"] == "C"
    assert selected["match_scope"] == "unit"

    changed, = parcel_candidates([feature("A", "300 ATLANTIC ST STE 100")], query, "Stamford")
    assert changed["selection_id"] != candidate["selection_id"]
    assert parcel_candidates([wrong], query, "Stamford") == []


def test_census_rejects_wrong_locality_and_explicit_zip():
    result = {
        "matchedAddress": "300 ATLANTIC ST, STAMFORD, CT, 06901",
        "addressComponents": {"city": "STAMFORD", "zip": "06901"},
    }
    assert compatible_matches([result], "", "300 Atlantic St Suite 100", "Stamford", "06901")
    assert not compatible_matches([result], "", "300 Atlantic St", "Stamford", "06103")
    assert not compatible_matches([result], "300 Atlantic St Norwalk CT", None, None, None)
    assert compatible_matches([result], "300 Atlantic St Stamford CT 06901", None, None, None)
