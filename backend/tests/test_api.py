#!/usr/bin/env python3
"""
Pytest integration tests for Flask REST API endpoints in backend/app.py.
Tests interact with Flask test client and live HAPI FHIR R4 server.
"""

import os
import sys
import pytest
import requests

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app, FHIR_BASE_URL


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_health_endpoint(client):
    """Test GET /api/health returns ok status and fhir status."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["fhir"] in ("healthy", "unhealthy")


def test_get_patients(client):
    """Test GET /api/patients returns list of seeded patients."""
    response = client.get("/api/patients")
    assert response.status_code == 200
    patients = response.get_json()
    assert isinstance(patients, list)
    assert len(patients) >= 5
    
    # Verify structure
    pat = patients[0]
    assert "id" in pat
    assert "name" in pat
    assert "phone" in pat


def test_get_pantries(client):
    """Test GET /api/pantries returns list of seeded food pantries."""
    response = client.get("/api/pantries")
    assert response.status_code == 200
    pantries = response.get_json()
    assert isinstance(pantries, list)
    assert len(pantries) >= 4
    
    pantry = pantries[0]
    assert "id" in pantry
    assert "name" in pantry
    assert "address" in pantry


def test_screening_positive(client):
    """Test POST /api/screenings with positive Hunger Vital Sign response triggers Condition creation."""
    payload = {
        "patient_id": "patient-maria-hernandez",
        "q1": "Often true",
        "q2": "Never true"
    }
    response = client.post("/api/screenings", json=payload)
    assert response.status_code in (200, 201)
    data = response.get_json()
    assert data["is_positive"] is True
    assert data["screening_id"] is not None
    assert data["condition_id"] is not None


def test_screening_negative(client):
    """Test POST /api/screenings with negative Hunger Vital Sign response does not create Condition."""
    payload = {
        "patient_id": "patient-james-wilson",
        "q1": "Never true",
        "q2": "Never true"
    }
    response = client.post("/api/screenings", json=payload)
    assert response.status_code in (200, 201)
    data = response.get_json()
    assert data["is_positive"] is False
    assert data["screening_id"] is not None
    assert data["condition_id"] is None


def test_closed_loop_referral_lifecycle(client):
    """Test full referral lifecycle: create active referral, list referrals, patch fulfillment status."""
    # 1. Create referral
    referral_payload = {
        "patient_id": "patient-maria-hernandez",
        "organization_id": "org-atlanta-community-food-bank",
        "notes": "Initial referral for emergency food boxes."
    }
    response = client.post("/api/referrals", json=referral_payload)
    assert response.status_code == 201
    data = response.get_json()
    referral_id = data["referral_id"]
    assert data["status"] == "active"
    assert referral_id is not None

    # 2. List referrals and verify it's present
    get_resp = client.get("/api/referrals")
    assert get_resp.status_code == 200
    referrals = get_resp.get_json()
    assert isinstance(referrals, list)
    matching = [r for r in referrals if r["id"] == referral_id]
    assert len(matching) == 1
    assert matching[0]["status"] == "active"

    # 3. Patch referral status to completed with fulfillment note
    patch_payload = {
        "status": "completed",
        "note": "Client picked up 3-day emergency food box on 2026-12-14."
    }
    patch_resp = client.patch(f"/api/referrals/{referral_id}", json=patch_payload)
    assert patch_resp.status_code == 200
    patch_data = patch_resp.get_json()
    assert patch_data["status"] == "completed"
    
    # 4. Verify completion via GET
    final_get = client.get("/api/referrals")
    final_referrals = final_get.get_json()
    final_match = [r for r in final_referrals if r["id"] == referral_id][0]
    assert final_match["status"] == "completed"
    assert any("picked up" in note for note in final_match["notes"])
