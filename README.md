# SDOH Food Insecurity Closed-Loop Referral Navigator

A production-grade, interoperable Healthcare IT application designed to screen patients for food insecurity, rank community food pantries using an explainable multi-criteria machine learning matching engine, and orchestrate closed-loop referrals via **HL7 FHIR R4**.

---

## 1. Project Overview & Clinical Problem

Social Determinants of Health (SDOH)—specifically food insecurity—significantly impact chronic disease management, emergency department utilization, and overall patient health outcomes. 

In clinical workflows, screening patients is only the first step. Without closed-loop referral tracking, clinicians have no visibility into whether a patient successfully connected with a community food resource. The **SDOH Food Insecurity Closed-Loop Referral Navigator** bridges this gap by combining validated clinical screening, intelligent geographic and capacity-based pantry matching, and real-time bidirectional referral tracking adhering strictly to HL7 FHIR R4 standards.

---

## 2. System Architecture & HL7 FHIR R4 Data Flow

The application is built on a modern decoupled architecture interacting directly with an HL7 FHIR R4 server:

- **Backend:** Python 3.12, Flask, SQLAlchemy, Requests (`HL7 FHIR R4 REST Client`)
- **FHIR Server:** HAPI FHIR R4 (`http://localhost:8080/fhir`) backed by PostgreSQL 16
- **Frontend:** React (Vite) + Tailwind CSS

### Strict FHIR R4 Clinical Workflow & Data Flow:
1. **Screening Intake (`QuestionnaireResponse`):**
   - Implements the validated 2-item Hunger Vital Sign™ (`LOINC 88122-7` and `LOINC 88123-5`).
   - A positive response ("Often true" or "Sometimes true" to either item) triggers a positive screen.
2. **Clinical Diagnosis (`Condition`):**
   - On positive screen, the backend automatically creates or updates an active clinical `Condition` linked to `Patient/{id}` using ICD-10 `Z59.41` (Food insecurity) and SNOMED CT `733423003`.
3. **Closed-Loop Referral (`ServiceRequest`):**
   - Creating a referral posts a FHIR `ServiceRequest` (`status: active`, `intent: order`) referencing the `Patient`, supporting `Condition`, and target food pantry `Organization`.
   - Community partner fulfillment updates `ServiceRequest.status` to `completed` with clinical and fulfillment `note` entries.

---

## 3. Explainable ML Pantry Matching Engine (`backend/matcher.py`)

To ensure optimal patient placement, the platform features a weighted multi-criteria SDOH pantry ranking engine scored on a **0–100 scale** with fully explainable `match_reasons`:

| Scoring Criterion | Weight | Evaluation Logic & Explainability |
| :--- | :---: | :--- |
| **ZIP Proximity** | **30%** | Exact ZIP match (+30 pts), same 3-digit regional prefix (+15 pts), or different region (+5 pts). |
| **Transit Accessibility** | **25%** | Full points if transit required and pantry is accessible (+25 pts); bonus points if not required but accessible (+20 pts). |
| **Household Capacity** | **20%** | Full points if pantry max capacity supports patient household size (`max_household_size >= size`); 0 pts if exceeded. |
| **Dietary Fit** | **15%** | Matches specific dietary needs (Halal, Kosher, Vegan, Gluten-Free) or general pantry offerings (+15 pts). |
| **Operating Hours / Urgency** | **10%** | Evaluates weekend operating hours availability (`weekend_hours`) for urgent or standard needs. |

---

## 4. Quickstart Guide

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+ & npm

### Step 1: Start Infrastructure (PostgreSQL & HAPI FHIR R4)
```bash
docker-compose up -d
```
Verify FHIR server health:
```bash
curl -sf http://localhost:8080/fhir/metadata > /dev/null && echo "HAPI FHIR is healthy!"
```

### Step 2: Backend Setup & Seeding
```bash
cd backend
python -m pip install -r requirements.txt
python seed_fhir.py
```

### Step 3: Frontend Setup (React + Vite + Tailwind)
```bash
cd ../frontend
npm install
npm run dev
```
Open your browser at `http://localhost:3000`.

### Step 4: Run Pytest Integration Test Suite
The test suite runs live integration tests against HAPI FHIR R4:
```bash
cd backend
python -m pytest tests/ -v
```
