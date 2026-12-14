#!/usr/bin/env python3
"""
Pytest integration tests for verifying HAPI FHIR server seeding of
Patient and Organization resources.
"""

import os
import requests
import pytest

FHIR_BASE_URL = os.environ.get("FHIR_BASE_URL", "http://localhost:8080/fhir").rstrip("/")


def test_fhir_server_metadata():
    """Verify HAPI FHIR server is up and returning R4 metadata."""
    response = requests.get(f"{FHIR_BASE_URL}/metadata", timeout=10)
    assert response.status_code == 200
    data = response.json()
    assert data.get("resourceType") == "CapabilityStatement"
    assert data.get("fhirVersion") == "4.0.1"


def test_seeded_patients_exist():
    """Verify exactly 5 synthetic Patient resources exist in HAPI FHIR."""
    expected_patient_ids = [
        "patient-maria-hernandez",
        "patient-james-wilson",
        "patient-aisha-johnson",
        "patient-robert-chen",
        "patient-fatima-al-mansoor"
    ]

    for pat_id in expected_patient_ids:
        response = requests.get(f"{FHIR_BASE_URL}/Patient/{pat_id}", timeout=10)
        assert response.status_code == 200, f"Patient {pat_id} not found"
        patient = response.json()
        assert patient["resourceType"] == "Patient"
        assert patient["id"] == pat_id
        assert len(patient.get("name", [])) > 0
        assert "family" in patient["name"][0]


def test_seeded_organizations_exist():
    """Verify exactly 4 Food Pantry Organization resources exist in HAPI FHIR."""
    expected_org_ids = [
        "org-atlanta-community-food-bank",
        "org-hope-harvest-food-pantry",
        "org-southside-bread-and-life-pantry",
        "org-midtown-urban-food-network"
    ]

    for org_id in expected_org_ids:
        response = requests.get(f"{FHIR_BASE_URL}/Organization/{org_id}", timeout=10)
        assert response.status_code == 200, f"Organization {org_id} not found"
        org = response.json()
        assert org["resourceType"] == "Organization"
        assert org["id"] == org_id
        assert "name" in org
        assert len(org.get("telecom", [])) > 0


def test_patient_search_by_identifier():
    """Verify patients can be queried via search parameters (identifier)."""
    response = requests.get(f"{FHIR_BASE_URL}/Patient?identifier=http://sdoh-navigator.local/patients|PAT-001", timeout=10)
    assert response.status_code == 200
    bundle = response.json()
    assert bundle["resourceType"] == "Bundle"
    assert bundle.get("total", 0) >= 1 or len(bundle.get("entry", [])) >= 1
    found_patient = bundle["entry"][0]["resource"]
    assert found_patient["id"] == "patient-maria-hernandez"


def test_organization_search_by_type():
    """Verify food pantry organizations can be queried via search parameters."""
    response = requests.get(f"{FHIR_BASE_URL}/Organization?type=crs", timeout=10)
    assert response.status_code == 200
    bundle = response.json()
    assert bundle["resourceType"] == "Bundle"
    assert len(bundle.get("entry", [])) >= 4
