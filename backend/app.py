#!/usr/bin/env python3
"""
Flask backend application for SDOH Food Insecurity Closed-Loop Referral Navigator.
Interacts directly with HAPI FHIR R4 REST server.
"""

import os
import logging
from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
import matcher

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("sdoh_backend")

app = Flask(__name__)
CORS(app)

FHIR_BASE_URL = os.environ.get("FHIR_BASE_URL", "http://localhost:8080/fhir").rstrip("/")


def fhir_request(method: str, endpoint: str, json_data: dict = None, params: dict = None) -> requests.Response:
    """Helper to make HTTP requests to HAPI FHIR server."""
    url = f"{FHIR_BASE_URL}/{endpoint.lstrip('/')}"
    headers = {
        "Content-Type": "application/fhir+json",
        "Accept": "application/fhir+json"
    }
    try:
        resp = requests.request(method, url, json=json_data, params=params, headers=headers, timeout=15)
        return resp
    except requests.RequestException as exc:
        logger.error("FHIR server communication error (%s %s): %s", method, url, exc)
        raise


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    try:
        resp = fhir_request("GET", "metadata")
        fhir_status = "healthy" if resp.status_code == 200 else "unhealthy"
    except Exception:
        fhir_status = "unreachable"
    return jsonify({"status": "ok", "fhir": fhir_status}), 200


@app.route("/api/patients", methods=["GET"])
def get_patients():
    """Query HAPI FHIR for Patient resources and return a clean JSON list."""
    try:
        resp = fhir_request("GET", "Patient", params={"_count": 50})
        if resp.status_code != 200:
            return jsonify({"error": "Failed to fetch patients from FHIR server"}), resp.status_code

        bundle = resp.json()
        patients = []
        for entry in bundle.get("entry", []):
            res = entry.get("resource", {})
            pat_id = res.get("id")
            names = res.get("name", [])
            full_name = "Unknown"
            if names:
                given = " ".join(names[0].get("given", []))
                family = names[0].get("family", "")
                full_name = f"{given} {family}".strip()

            telecoms = res.get("telecom", [])
            phone = next((t.get("value") for t in telecoms if t.get("system") == "phone"), None)
            email = next((t.get("value") for t in telecoms if t.get("system") == "email"), None)

            address = res.get("address", [{}])[0]
            address_str = ", ".join(address.get("line", []))
            if address.get("city"):
                address_str += f", {address.get('city')}"
            if address.get("state"):
                address_str += f" {address.get('state')}"
            if address.get("postalCode"):
                address_str += f" {address.get('postalCode')}"

            patients.append({
                "id": pat_id,
                "name": full_name,
                "gender": res.get("gender"),
                "birthDate": res.get("birthDate"),
                "phone": phone,
                "email": email,
                "address": address_str.strip(", ")
            })

        return jsonify(patients), 200
    except Exception as exc:
        logger.exception("Error in get_patients: %s", exc)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/pantries", methods=["GET"])
def get_pantries():
    """Query HAPI FHIR for Organization resources (food pantries) and return clean list."""
    try:
        resp = fhir_request("GET", "Organization", params={"_count": 50})
        if resp.status_code != 200:
            return jsonify({"error": "Failed to fetch organizations from FHIR server"}), resp.status_code

        bundle = resp.json()
        pantries = []
        for entry in bundle.get("entry", []):
            res = entry.get("resource", {})
            org_id = res.get("id")
            name = res.get("name")
            
            telecoms = res.get("telecom", [])
            phone = next((t.get("value") for t in telecoms if t.get("system") == "phone"), None)
            email = next((t.get("value") for t in telecoms if t.get("system") == "email"), None)
            url = next((t.get("value") for t in telecoms if t.get("system") == "url"), None)

            address = res.get("address", [{}])[0]
            address_str = ", ".join(address.get("line", []))
            if address.get("city"):
                address_str += f", {address.get('city')}"
            if address.get("state"):
                address_str += f" {address.get('state')}"
            if address.get("postalCode"):
                address_str += f" {address.get('postalCode')}"

            pantry_type = "Food Pantry / Community Service"
            types = res.get("type", [])
            if types and "text" in types[0]:
                pantry_type = types[0]["text"]

            pantries.append({
                "id": org_id,
                "name": name,
                "type": pantry_type,
                "phone": phone,
                "email": email,
                "url": url,
                "address": address_str.strip(", ")
            })

        return jsonify(pantries), 200
    except Exception as exc:
        logger.exception("Error in get_pantries: %s", exc)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/pantries/match", methods=["POST"])
def match_pantries():
    """
    Accepts patient_id and optional constraints (needs_transit, household_size, dietary_need, urgent).
    Fetches patient and organizations from HAPI FHIR R4, runs matcher.rank_pantries(),
    and returns ranked pantries with scores and match reasons.
    """
    data = request.get_json() or {}
    patient_id = data.get("patient_id")
    if not patient_id:
        return jsonify({"error": "Missing required field: patient_id"}), 400

    needs_transit = bool(data.get("needs_transit", False))
    household_size = int(data.get("household_size", 1))
    dietary_need = data.get("dietary_need")
    urgent = bool(data.get("urgent", False))

    try:
        # 1. Fetch Patient from FHIR
        pat_resp = fhir_request("GET", f"Patient/{patient_id}")
        if pat_resp.status_code != 200:
            return jsonify({"error": f"Patient/{patient_id} not found in FHIR server"}), 404
        patient_resource = pat_resp.json()

        # 2. Fetch Organizations (Pantries) from FHIR
        org_resp = fhir_request("GET", "Organization", params={"_count": 50})
        if org_resp.status_code != 200:
            return jsonify({"error": "Failed to fetch organizations from FHIR server"}), org_resp.status_code

        org_bundle = org_resp.json()
        pantry_resources = [entry.get("resource", {}) for entry in org_bundle.get("entry", [])]

        # 3. Run ranking engine
        ranked = matcher.rank_pantries(
            patient_resource=patient_resource,
            pantry_resources=pantry_resources,
            needs_transit=needs_transit,
            household_size=household_size,
            dietary_need=dietary_need,
            urgent=urgent
        )

        return jsonify(ranked), 200
    except Exception as exc:
        logger.exception("Error in match_pantries: %s", exc)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/screenings", methods=["POST"])
def post_screening():
    """
    Accepts patient_id and 2 Hunger Vital Sign responses (q1, q2).
    Values expected: 'Often true', 'Sometimes true', 'Never true', or similar string/code.
    Creates FHIR QuestionnaireResponse (LOINC 88122-7 and 88123-5).
    If either answer is positive ('Often true' / 'Sometimes true'), creates/updates active FHIR Condition
    with ICD-10 Z59.41 and SNOMED 733423003.
    """
    data = request.get_json() or {}
    patient_id = data.get("patient_id")
    q1 = data.get("q1")  # e.g., "Often true", "Sometimes true", "Never true"
    q2 = data.get("q2")

    if not patient_id or q1 is None or q2 is None:
        return jsonify({"error": "Missing required fields: patient_id, q1, q2"}), 400

    # Determine positivity: "Often true" or "Sometimes true" in either item
    positive_answers = {"often true", "sometimes true"}
    is_positive = (str(q1).strip().lower() in positive_answers) or (str(q2).strip().lower() in positive_answers)

    # 1. Create QuestionnaireResponse FHIR resource
    qr_resource = {
        "resourceType": "QuestionnaireResponse",
        "status": "completed",
        "subject": {
            "reference": f"Patient/{patient_id}"
        },
        "item": [
            {
                "linkId": "88122-7",
                "text": "Within the past 12 months, we worried whether our food would run out before we got money to buy more.",
                "answer": [{"valueString": str(q1)}]
            },
            {
                "linkId": "88123-5",
                "text": "Within the past 12 months, the food we bought just didn't last and we didn't have money to get more.",
                "answer": [{"valueString": str(q2)}]
            }
        ]
    }

    resp = fhir_request("POST", "QuestionnaireResponse", json_data=qr_resource)
    if resp.status_code not in (200, 201):
        return jsonify({"error": "Failed to create QuestionnaireResponse in FHIR server", "details": resp.text}), resp.status_code

    qr_result = resp.json()
    qr_id = qr_result.get("id")

    condition_result = None
    condition_id = None

    if is_positive:
        # Check if an active Food Insecurity condition already exists for this patient
        search_resp = fhir_request("GET", "Condition", params={
            "patient": f"Patient/{patient_id}",
            "code": "Z59.41"
        })
        
        existing_condition_id = None
        if search_resp.status_code == 200:
            bundle = search_resp.json()
            entries = bundle.get("entry", [])
            if entries:
                existing_condition_id = entries[0]["resource"].get("id")

        condition_resource = {
            "resourceType": "Condition",
            "clinicalStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                        "code": "active",
                        "display": "Active"
                    }
                ]
            },
            "verificationStatus": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                        "code": "confirmed",
                        "display": "Confirmed"
                    }
                ]
            },
            "category": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                            "code": "problem-list-item",
                            "display": "Problem List Item"
                        }
                    ]
                }
            ],
            "code": {
                "coding": [
                    {
                        "system": "http://hl7.org/fhir/sid/icd-10",
                        "code": "Z59.41",
                        "display": "Food insecurity"
                    },
                    {
                        "system": "http://snomed.info/sct",
                        "code": "733423003",
                        "display": "Food insecurity (finding)"
                    }
                ],
                "text": "Food insecurity"
            },
            "subject": {
                "reference": f"Patient/{patient_id}"
            }
        }

        if existing_condition_id:
            condition_resource["id"] = existing_condition_id
            cond_resp = fhir_request("PUT", f"Condition/{existing_condition_id}", json_data=condition_resource)
        else:
            cond_resp = fhir_request("POST", "Condition", json_data=condition_resource)

        if cond_resp.status_code in (200, 201):
            condition_result = cond_resp.json()
            condition_id = condition_result.get("id")
        else:
            logger.error("Failed to create/update Condition: %s", cond_resp.text)

    status_code = 201 if resp.status_code == 201 else 200
    return jsonify({
        "screening_id": qr_id,
        "is_positive": is_positive,
        "questionnaire_response": qr_result,
        "condition_id": condition_id,
        "condition": condition_result
    }), status_code


@app.route("/api/referrals", methods=["GET"])
def get_referrals():
    """Query HAPI FHIR for ServiceRequest resources (referrals) and return clean list."""
    try:
        resp = fhir_request("GET", "ServiceRequest", params={"_count": 50})
        if resp.status_code != 200:
            return jsonify({"error": "Failed to fetch ServiceRequests from FHIR server"}), resp.status_code

        bundle = resp.json()
        referrals = []
        for entry in bundle.get("entry", []):
            res = entry.get("resource", {})
            ref_id = res.get("id")
            status = res.get("status")
            intent = res.get("intent")
            
            patient_ref = res.get("subject", {}).get("reference", "")
            org_ref = res.get("performer", [{}])[0].get("reference", "")
            
            notes = [n.get("text") for n in res.get("note", [])]

            referrals.append({
                "id": ref_id,
                "status": status,
                "intent": intent,
                "patient_reference": patient_ref,
                "organization_reference": org_ref,
                "authoredOn": res.get("authoredOn"),
                "notes": notes
            })

        return jsonify(referrals), 200
    except Exception as exc:
        logger.exception("Error in get_referrals: %s", exc)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/referrals", methods=["POST"])
def post_referral():
    """
    Creates a closed-loop FHIR ServiceRequest (status: active, intent: order)
    referencing Patient, Condition, and pantry Organization.
    """
    data = request.get_json() or {}
    patient_id = data.get("patient_id")
    organization_id = data.get("organization_id")
    condition_id = data.get("condition_id")
    notes = data.get("notes", "Food insecurity referral initiated.")

    if not patient_id or not organization_id:
        return jsonify({"error": "Missing required fields: patient_id, organization_id"}), 400

    service_request = {
        "resourceType": "ServiceRequest",
        "status": "active",
        "intent": "order",
        "category": [
            {
                "coding": [
                    {
                        "system": "http://snomed.info/sct",
                        "code": "410390005",
                        "display": "Care management"
                    }
                ],
                "text": "Food Insecurity Referral"
            }
        ],
        "code": {
            "coding": [
                {
                    "system": "http://snomed.info/sct",
                    "code": "733423003",
                    "display": "Food insecurity (finding)"
                }
            ],
            "text": "Referral for food assistance"
        },
        "subject": {
            "reference": f"Patient/{patient_id}"
        },
        "performer": [
            {
                "reference": f"Organization/{organization_id}"
            }
        ],
        "note": [
            {
                "text": notes
            }
        ]
    }

    if condition_id:
        service_request["supportingInfo"] = [
            {
                "reference": f"Condition/{condition_id}"
            }
        ]

    resp = fhir_request("POST", "ServiceRequest", json_data=service_request)
    if resp.status_code not in (200, 201):
        return jsonify({"error": "Failed to create ServiceRequest in FHIR server", "details": resp.text}), resp.status_code

    result = resp.json()
    return jsonify({
        "referral_id": result.get("id"),
        "status": result.get("status"),
        "service_request": result
    }), 201


@app.route("/api/referrals/<referral_id>", methods=["PATCH"])
def patch_referral(referral_id):
    """
    Updates FHIR ServiceRequest status (e.g. from active to completed)
    and adds fulfillment notes.
    """
    data = request.get_json() or {}
    new_status = data.get("status")  # e.g., "completed", "active", "revoked"
    note_text = data.get("note")

    # Fetch existing ServiceRequest first
    get_resp = fhir_request("GET", f"ServiceRequest/{referral_id}")
    if get_resp.status_code != 200:
        return jsonify({"error": f"ServiceRequest {referral_id} not found"}), 404

    sr = get_resp.json()

    if new_status:
        sr["status"] = new_status

    if note_text:
        if "note" not in sr:
            sr["note"] = []
        sr["note"].append({"text": note_text})

    put_resp = fhir_request("PUT", f"ServiceRequest/{referral_id}", json_data=sr)
    if put_resp.status_code not in (200, 201):
        return jsonify({"error": "Failed to update ServiceRequest", "details": put_resp.text}), put_resp.status_code

    updated_sr = put_resp.json()
    return jsonify({
        "referral_id": updated_sr.get("id"),
        "status": updated_sr.get("status"),
        "service_request": updated_sr
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
