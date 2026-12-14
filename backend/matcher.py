"""
Weighted SDOH pantry ranking and matching engine.
Scores pantries on 0-100 scale based on ZIP proximity, transit accessibility,
household capacity, dietary fit, and operating hours / urgency.
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("sdoh_matcher")


def extract_extension_value(resource: Dict[str, Any], url_suffix: str) -> Any:
    """Helper to extract extension value from FHIR Organization resource."""
    extensions = resource.get("extension", [])
    for ext in extensions:
        url = ext.get("url", "")
        if url.endswith(url_suffix):
            for val_key in ("valueString", "valueBoolean", "valueInteger", "valueDecimal", "valueCode"):
                if val_key in ext:
                    return ext[val_key]
    return None


def parse_pantry(resource: Dict[str, Any]) -> Dict[str, Any]:
    """Parse FHIR Organization resource into a clean pantry dict with extracted extension metadata."""
    org_id = resource.get("id")
    name = resource.get("name")

    telecoms = resource.get("telecom", [])
    phone = next((t.get("value") for t in telecoms if t.get("system") == "phone"), None)
    email = next((t.get("value") for t in telecoms if t.get("system") == "email"), None)
    url = next((t.get("value") for t in telecoms if t.get("system") == "url"), None)

    address = resource.get("address", [{}])[0]
    address_str = ", ".join(address.get("line", []))
    if address.get("city"):
        address_str += f", {address.get('city')}"
    if address.get("state"):
        address_str += f" {address.get('state')}"
    if address.get("postalCode"):
        address_str += f" {address.get('postalCode')}"

    pantry_type = "Food Pantry / Community Service"
    types = resource.get("type", [])
    if types and "text" in types[0]:
        pantry_type = types[0]["text"]

    # Extract metadata extensions
    zip_code = extract_extension_value(resource, "zip-code") or address.get("postalCode", "")
    transit_accessible = extract_extension_value(resource, "transit-accessible")
    if transit_accessible is None:
        transit_accessible = True  # default assumption

    max_household_size = extract_extension_value(resource, "max-household-size")
    if max_household_size is None:
        max_household_size = 4

    dietary_str = extract_extension_value(resource, "dietary-options")
    if dietary_str:
        dietary_options = [d.strip().lower() for d in str(dietary_str).split(",")]
    else:
        dietary_options = ["general"]

    weekend_hours = extract_extension_value(resource, "weekend-hours")
    if weekend_hours is None:
        weekend_hours = False

    return {
        "id": org_id,
        "name": name,
        "type": pantry_type,
        "phone": phone,
        "email": email,
        "url": url,
        "address": address_str.strip(", "),
        "zip_code": str(zip_code).strip(),
        "transit_accessible": bool(transit_accessible),
        "max_household_size": int(max_household_size),
        "dietary_options": dietary_options,
        "weekend_hours": bool(weekend_hours)
    }


def parse_patient_zip(patient_resource: Dict[str, Any]) -> str:
    """Extract postal code from FHIR Patient resource."""
    addresses = patient_resource.get("address", [])
    if addresses:
        return str(addresses[0].get("postalCode", "")).strip()
    return ""


def rank_pantries(
    patient_resource: Dict[str, Any],
    pantry_resources: List[Dict[str, Any]],
    needs_transit: bool = False,
    household_size: int = 1,
    dietary_need: Optional[str] = None,
    urgent: bool = False
) -> List[Dict[str, Any]]:
    """
    Ranks food pantry organizations for a given patient based on weighted criteria (0-100 scale):
    1. ZIP Proximity (30 pts max)
    2. Transit Accessibility (25 pts max)
    3. Household Capacity (20 pts max)
    4. Dietary Fit (15 pts max)
    5. Operating Hours / Urgency (10 pts max)

    Returns list of pantries sorted by match_score descending, each with match_score and match_reasons.
    """
    patient_zip = parse_patient_zip(patient_resource)
    ranked_results = []

    for org_res in pantry_resources:
        pantry = parse_pantry(org_res)
        score = 0.0
        reasons = []

        # 1. ZIP Proximity (30 pts)
        pantry_zip = pantry["zip_code"]
        if patient_zip and pantry_zip:
            if patient_zip == pantry_zip:
                score += 30.0
                reasons.append(f"Exact ZIP code match ({patient_zip})")
            elif patient_zip[:3] == pantry_zip[:3]:
                score += 15.0
                reasons.append(f"Same regional ZIP area ({pantry_zip[:3]}xx)")
            else:
                score += 5.0
                reasons.append("Different regional ZIP area")
        else:
            score += 15.0
            reasons.append("ZIP proximity neutral (missing location data)")

        # 2. Transit Accessibility (25 pts)
        if needs_transit:
            if pantry["transit_accessible"]:
                score += 25.0
                reasons.append("Meets transit accessibility requirement")
            else:
                # 0 pts if transit required but not accessible
                reasons.append("Does not meet transit accessibility requirement")
        else:
            if pantry["transit_accessible"]:
                score += 20.0
                reasons.append("Transit accessible location (bonus)")
            else:
                score += 10.0
                reasons.append("Standard transit availability")

        # 3. Household Capacity (20 pts)
        max_cap = pantry["max_household_size"]
        if max_cap >= household_size:
            score += 20.0
            reasons.append(f"Supports household size ({household_size} <= max {max_cap})")
        else:
            # Capacity exceeded
            score += 0.0
            reasons.append(f"Household size exceeds pantry capacity ({household_size} > max {max_cap})")

        # 4. Dietary Fit (15 pts)
        if dietary_need:
            need_lower = dietary_need.strip().lower()
            if need_lower in pantry["dietary_options"] or "general" in pantry["dietary_options"]:
                score += 15.0
                reasons.append(f"Matches dietary requirement: {dietary_need}")
            else:
                score += 5.0
                reasons.append(f"Dietary requirement not explicitly listed ({dietary_need})")
        else:
            score += 12.0
            reasons.append("General dietary options available")

        # 5. Operating Hours / Urgency (10 pts)
        if urgent:
            if pantry["weekend_hours"]:
                score += 10.0
                reasons.append("Weekend hours available for urgent request")
            else:
                score += 3.0
                reasons.append("Limited weekend hours for urgent request")
        else:
            if pantry["weekend_hours"]:
                score += 8.0
                reasons.append("Weekend hours available")
            else:
                score += 5.0
                reasons.append("Standard weekday operating hours")

        final_score = round(min(max(score, 0.0), 100.0), 1)

        result_item = dict(pantry)
        result_item["match_score"] = final_score
        result_item["match_reasons"] = reasons
        ranked_results.append(result_item)

    # Sort by match_score descending
    ranked_results.sort(key=lambda x: x["match_score"], reverse=True)
    return ranked_results
