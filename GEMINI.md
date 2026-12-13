# Project: SDOH Food Insecurity Closed-Loop Referral Navigator

## Architecture & Stack
- **Backend:** Python 3.12, Flask, SQLAlchemy, `requests` (HL7 FHIR R4 REST client)
- **FHIR Server:** HAPI FHIR R4 (`http://localhost:8080/fhir`)
- **Database:** PostgreSQL 16 (stores local app metadata, user roles, and ML ranking weights)
- **Frontend:** React (Vite) + Tailwind CSS

## Strict FHIR R4 Data Contracts
1. **Screening Intake (`QuestionnaireResponse`):**
   - Implement the 2-item Hunger Vital Sign™ (`LOINC 88122-7` and `LOINC 88123-5`).
   - A response of "Often true" or "Sometimes true" to either item triggers a positive screen.
2. **Clinical Diagnosis (`Condition`):**
   - On positive screen, create/update an active `Condition` linked to `Patient/{id}` using ICD-10 `Z59.41` (Food insecurity) and SNOMED CT `733423003`.
3. **Closed-Loop Referral (`ServiceRequest`):**
   - Creating a referral posts a `ServiceRequest` (`status: active`, `intent: order`) referencing the `Patient`, supporting `Condition`, and target food pantry `Organization`.
   - Community partner acceptance updates `ServiceRequest.status` to `active` with a `note`; fulfillment updates `ServiceRequest.status` to `completed`.

## Agent Workflow & Verification Rules
- Never invent custom FHIR resource types or bypass the HAPI FHIR server for clinical/referral state.
- After modifying backend or Docker files, always verify HAPI FHIR health via `curl -sf http://localhost:8080/fhir/metadata > /dev/null`.
- Every new Flask endpoint must include a `pytest` integration test in `backend/tests/` that runs against the live Docker stack.
- Keep commits modular: separate infrastructure, backend FHIR routes, frontend views, and ML ranking logic.
