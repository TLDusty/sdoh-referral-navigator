#!/usr/bin/env python3
"""
Seed script to idempotently load synthetic Patient and Food Pantry Organization
resources into HAPI FHIR R4.
"""

import os
import sys
import logging
from typing import Any, Dict, List
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("seed_fhir")

FHIR_BASE_URL = os.environ.get("FHIR_BASE_URL", "http://localhost:8080/fhir").rstrip("/")

PATIENTS: List[Dict[str, Any]] = [
    {
        "resourceType": "Patient",
        "id": "patient-maria-hernandez",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/patients",
                "value": "PAT-001"
            }
        ],
        "active": True,
        "name": [
            {
                "use": "official",
                "family": "Hernandez",
                "given": ["Maria", "Elena"]
            }
        ],
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-0142",
                "use": "mobile"
            },
            {
                "system": "email",
                "value": "maria.hernandez@example.org"
            }
        ],
        "gender": "female",
        "birthDate": "1986-07-15",
        "address": [
            {
                "use": "home",
                "line": ["1428 Oak Street SW"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30310",
                "country": "USA"
            }
        ]
    },
    {
        "resourceType": "Patient",
        "id": "patient-james-wilson",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/patients",
                "value": "PAT-002"
            }
        ],
        "active": True,
        "name": [
            {
                "use": "official",
                "family": "Wilson",
                "given": ["James", "Edward"]
            }
        ],
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-0188",
                "use": "home"
            },
            {
                "system": "email",
                "value": "jwilson72@example.org"
            }
        ],
        "gender": "male",
        "birthDate": "1972-11-03",
        "address": [
            {
                "use": "home",
                "line": ["752 Martin Luther King Jr Dr NW"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30314",
                "country": "USA"
            }
        ]
    },
    {
        "resourceType": "Patient",
        "id": "patient-aisha-johnson",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/patients",
                "value": "PAT-003"
            }
        ],
        "active": True,
        "name": [
            {
                "use": "official",
                "family": "Johnson",
                "given": ["Aisha", "Nicole"]
            }
        ],
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-0219",
                "use": "mobile"
            },
            {
                "system": "email",
                "value": "aisha.j@example.org"
            }
        ],
        "gender": "female",
        "birthDate": "1995-02-28",
        "address": [
            {
                "use": "home",
                "line": ["305 Boulevard NE", "Apt 4B"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30312",
                "country": "USA"
            }
        ]
    },
    {
        "resourceType": "Patient",
        "id": "patient-robert-chen",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/patients",
                "value": "PAT-004"
            }
        ],
        "active": True,
        "name": [
            {
                "use": "official",
                "family": "Chen",
                "given": ["Robert", "David"]
            }
        ],
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-0374",
                "use": "home"
            },
            {
                "system": "email",
                "value": "rchen58@example.org"
            }
        ],
        "gender": "male",
        "birthDate": "1958-09-19",
        "address": [
            {
                "use": "home",
                "line": ["5100 Buford Hwy NE"],
                "city": "Doraville",
                "state": "GA",
                "postalCode": "30340",
                "country": "USA"
            }
        ]
    },
    {
        "resourceType": "Patient",
        "id": "patient-fatima-al-mansoor",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/patients",
                "value": "PAT-005"
            }
        ],
        "active": True,
        "name": [
            {
                "use": "official",
                "family": "Al-Mansoor",
                "given": ["Fatima", "Zahra"]
            }
        ],
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-0455",
                "use": "mobile"
            },
            {
                "system": "email",
                "value": "fatima.am@example.org"
            }
        ],
        "gender": "female",
        "birthDate": "2001-05-24",
        "address": [
            {
                "use": "home",
                "line": ["820 Ralph David Abernathy Blvd"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30310",
                "country": "USA"
            }
        ]
    }
]

ORGANIZATIONS: List[Dict[str, Any]] = [
    {
        "resourceType": "Organization",
        "id": "org-atlanta-community-food-bank",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/organizations",
                "value": "ORG-PANTRY-001"
            }
        ],
        "active": True,
        "type": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/organization-type",
                        "code": "crs",
                        "display": "Community/Social Services"
                    }
                ],
                "text": "Food Bank / Emergency Food Assistance"
            }
        ],
        "name": "Atlanta Community Food Bank Hub",
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 892-9333",
                "use": "work"
            },
            {
                "system": "email",
                "value": "referrals@acfb-hub.org",
                "use": "work"
            },
            {
                "system": "url",
                "value": "https://www.acfb.org",
                "use": "work"
            }
        ],
        "address": [
            {
                "use": "work",
                "line": ["3400 North Desert Drive"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30344",
                "country": "USA"
            }
        ],
        "extension": [
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/zip-code",
                "valueString": "30344"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/transit-accessible",
                "valueBoolean": True
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/max-household-size",
                "valueInteger": 8
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/dietary-options",
                "valueString": "general,halal,kosher,vegan,gluten-free"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/weekend-hours",
                "valueBoolean": True
            }
        ]
    },
    {
        "resourceType": "Organization",
        "id": "org-hope-harvest-food-pantry",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/organizations",
                "value": "ORG-PANTRY-002"
            }
        ],
        "active": True,
        "type": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/organization-type",
                        "code": "crs",
                        "display": "Community/Social Services"
                    }
                ],
                "text": "Neighborhood Food Pantry"
            }
        ],
        "name": "Hope Harvest Neighborhood Food Pantry",
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-7890",
                "use": "work"
            },
            {
                "system": "email",
                "value": "intake@hopeharvestpantry.org",
                "use": "work"
            }
        ],
        "address": [
            {
                "use": "work",
                "line": ["1080 Donald Lee Hollowell Pkwy NW"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30318",
                "country": "USA"
            }
        ],
        "extension": [
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/zip-code",
                "valueString": "30318"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/transit-accessible",
                "valueBoolean": True
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/max-household-size",
                "valueInteger": 5
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/dietary-options",
                "valueString": "general,vegan,gluten-free"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/weekend-hours",
                "valueBoolean": False
            }
        ]
    },
    {
        "resourceType": "Organization",
        "id": "org-southside-bread-and-life-pantry",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/organizations",
                "value": "ORG-PANTRY-003"
            }
        ],
        "active": True,
        "type": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/organization-type",
                        "code": "crs",
                        "display": "Community/Social Services"
                    }
                ],
                "text": "Faith-Based Community Pantry"
            }
        ],
        "name": "Southside Bread & Life Community Pantry",
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-6211",
                "use": "work"
            },
            {
                "system": "email",
                "value": "help@southsidebreadlife.org",
                "use": "work"
            }
        ],
        "address": [
            {
                "use": "work",
                "line": ["215 Lakewood Way SW"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30315",
                "country": "USA"
            }
        ],
        "extension": [
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/zip-code",
                "valueString": "30315"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/transit-accessible",
                "valueBoolean": False
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/max-household-size",
                "valueInteger": 4
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/dietary-options",
                "valueString": "general,halal"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/weekend-hours",
                "valueBoolean": True
            }
        ]
    },
    {
        "resourceType": "Organization",
        "id": "org-midtown-urban-food-network",
        "identifier": [
            {
                "system": "http://sdoh-navigator.local/organizations",
                "value": "ORG-PANTRY-004"
            }
        ],
        "active": True,
        "type": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/organization-type",
                        "code": "crs",
                        "display": "Community/Social Services"
                    }
                ],
                "text": "Urban Food & Nutrition Center"
            }
        ],
        "name": "Midtown Urban Food & Wellness Network",
        "telecom": [
            {
                "system": "phone",
                "value": "(404) 555-3490",
                "use": "work"
            },
            {
                "system": "email",
                "value": "intake@midtownfoodnetwork.org",
                "use": "work"
            }
        ],
        "address": [
            {
                "use": "work",
                "line": ["630 10th St NW"],
                "city": "Atlanta",
                "state": "GA",
                "postalCode": "30318",
                "country": "USA"
            }
        ],
        "extension": [
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/zip-code",
                "valueString": "30318"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/transit-accessible",
                "valueBoolean": True
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/max-household-size",
                "valueInteger": 6
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/dietary-options",
                "valueString": "general,vegan,kosher"
            },
            {
                "url": "http://sdoh-navigator.local/fhir/StructureDefinition/weekend-hours",
                "valueBoolean": True
            }
        ]
    }
]


def upsert_fhir_resource(base_url: str, resource: Dict[str, Any], timeout: int = 15) -> Dict[str, Any]:
    """
    Idempotently upsert a FHIR resource using PUT /<resourceType>/<id>.
    Returns the created or updated FHIR resource response JSON.
    """
    resource_type = resource.get("resourceType")
    resource_id = resource.get("id")
    if not resource_type or not resource_id:
        raise ValueError("Resource must have both resourceType and id")

    url = f"{base_url}/{resource_type}/{resource_id}"
    headers = {
        "Content-Type": "application/fhir+json",
        "Accept": "application/fhir+json"
    }

    response = requests.put(url, json=resource, headers=headers, timeout=timeout)
    if response.status_code not in (200, 201):
        logger.error(
            "Failed to upsert %s/%s. Status: %s, Response: %s",
            resource_type, resource_id, response.status_code, response.text
        )
        response.raise_for_status()

    action = "Created" if response.status_code == 201 else "Updated"
    logger.info("%s %s/%s (Status: %s)", action, resource_type, resource_id, response.status_code)
    return response.json()


def seed_patients(base_url: str = FHIR_BASE_URL) -> List[Dict[str, Any]]:
    """Seed synthetic patients into FHIR server."""
    logger.info("Seeding %d synthetic Patient resources...", len(PATIENTS))
    results = []
    for patient in PATIENTS:
        res = upsert_fhir_resource(base_url, patient)
        results.append(res)
    return results


def seed_organizations(base_url: str = FHIR_BASE_URL) -> List[Dict[str, Any]]:
    """Seed food pantry organizations into FHIR server."""
    logger.info("Seeding %d Food Pantry Organization resources...", len(ORGANIZATIONS))
    results = []
    for org in ORGANIZATIONS:
        res = upsert_fhir_resource(base_url, org)
        results.append(res)
    return results


def seed_all(base_url: str = FHIR_BASE_URL) -> Dict[str, List[Dict[str, Any]]]:
    """Idempotently seed all synthetic resources (Patients & Organizations)."""
    logger.info("Starting FHIR seeding to: %s", base_url)
    patients = seed_patients(base_url)
    orgs = seed_organizations(base_url)
    logger.info("Seeding completed successfully: %d patients, %d organizations.", len(patients), len(orgs))
    return {
        "patients": patients,
        "organizations": orgs
    }


def main():
    try:
        seed_all()
    except Exception as exc:
        logger.exception("FHIR seeding failed: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
