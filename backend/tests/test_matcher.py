"""
Pytest integration and unit tests for backend/matcher.py and POST /api/pantries/match endpoint.
Verifies that ranking order changes appropriately when transit, household, or dietary constraints change.
"""

import os
import sys
import pytest

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import matcher
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_pantry_match_endpoint_basic(client):
    """Test POST /api/pantries/match returns ranked pantries with scores and reasons."""
    payload = {
        "patient_id": "patient-maria-hernandez",
        "needs_transit": True,
        "household_size": 2
    }
    response = client.post("/api/pantries/match", json=payload)
    assert response.status_code == 200
    pantries = response.get_json()
    assert isinstance(pantries, list)
    assert len(pantries) >= 4
    
    # Check structure of top result
    top_pantry = pantries[0]
    assert "id" in top_pantry
    assert "match_score" in top_pantry
    assert "match_reasons" in top_pantry
    assert isinstance(top_pantry["match_score"], (int, float))
    assert isinstance(top_pantry["match_reasons"], list)


def test_pantry_match_transit_shift(client):
    """Test that ranking shift occurs when needs_transit is toggled."""
    # Request with transit required
    payload_transit = {
        "patient_id": "patient-maria-hernandez",
        "needs_transit": True
    }
    resp1 = client.post("/api/pantries/match", json=payload_transit)
    assert resp1.status_code == 200
    pantries_transit = resp1.get_json()

    # Request without transit required
    payload_no_transit = {
        "patient_id": "patient-maria-hernandez",
        "needs_transit": False
    }
    resp2 = client.post("/api/pantries/match", json=payload_no_transit)
    assert resp2.status_code == 200
    pantries_no_transit = resp2.get_json()

    # Verify scores differ or transit-accessible pantry is boosted when transit is needed
    southside = next((p for p in pantries_transit if p["id"] == "org-southside-bread-and-life-pantry"), None)
    southside_no = next((p for p in pantries_no_transit if p["id"] == "org-southside-bread-and-life-pantry"), None)

    assert southside is not None
    assert southside_no is not None
    # Southside is transit_accessible = False
    # When needs_transit=True, it should receive lower transit points than when needs_transit=False
    assert southside["match_score"] <= southside_no["match_score"]


def test_pantry_match_household_shift(client):
    """Test that pantry capacity constraints affect ranking when household size is large."""
    # Large household size (7) exceeds Southside (max 4) and Hope Harvest (max 5)
    payload = {
        "patient_id": "patient-maria-hernandez",
        "household_size": 7
    }
    response = client.post("/api/pantries/match", json=payload)
    assert response.status_code == 200
    pantries = response.get_json()

    southside = next((p for p in pantries if p["id"] == "org-southside-bread-and-life-pantry"), None)
    acfb = next((p for p in pantries if p["id"] == "org-atlanta-community-food-bank"), None) # max 8

    assert southside is not None
    assert acfb is not None

    # ACFB supports household size 7 (max 8), whereas Southside does not (max 4)
    assert acfb["match_score"] > southside["match_score"]
    assert any("exceeds pantry capacity" in r for r in southside["match_reasons"])


def test_pantry_match_dietary_shift(client):
    """Test that dietary need (e.g. halal) boosts matching pantries."""
    payload_halal = {
        "patient_id": "patient-maria-hernandez",
        "dietary_need": "halal"
    }
    response = client.post("/api/pantries/match", json=payload_halal)
    assert response.status_code == 200
    pantries = response.get_json()

    top_pantry = pantries[0]
    assert any("halal" in r.lower() or "dietary" in r.lower() for r in top_pantry["match_reasons"])


def test_matcher_unit_function():
    """Direct unit test of matcher.rank_pantries function."""
    patient = {
        "resourceType": "Patient",
        "address": [{"postalCode": "30310"}]
    }
    orgs = [
        {
            "resourceType": "Organization",
            "id": "pantry-1",
            "name": "Pantry 1",
            "address": [{"postalCode": "30310"}],
            "extension": [
                {"url": "...", "valueString": "30310"},
                {"url": "...", "valueBoolean": True},
                {"url": "...", "valueInteger": 6},
                {"url": "...", "valueString": "general,halal"},
                {"url": "...", "valueBoolean": True}
            ]
        }
    ]
    ranked = matcher.rank_pantries(patient, orgs, needs_transit=True, household_size=2, dietary_need="halal", urgent=True)
    assert len(ranked) == 1
    assert ranked[0]["match_score"] > 80.0
