# 🛡️ API Contract Drift Detection and Prevention Platform
### *Automated Consumer-Driven Contract Verification for Independently Deployed Microservices*

---

[![CI Pipeline](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-blue?logo=github-actions&logoColor=white)](.github/workflows/contract-verification.yml)
[![Tests](https://img.shields.io/badge/Tests-32%20Passing-success?logo=pytest&logoColor=white)](tests/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Framework-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Contract Testing](https://img.shields.io/badge/Contract%20Testing-Pact%20v3-red?logo=pact&logoColor=white)](https://docs.pact.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 📑 Table of Contents
1. [Project Abstract](#-project-abstract)
2. [The Core Problem: API Drift & Integration Failures](#-the-core-problem-api-drift--integration-failures)
3. [Proposed Solution: Consumer-Driven Contract Testing](#-proposed-solution-consumer-driven-contract-testing)
4. [System Architecture & Workflow](#-system-architecture--workflow)
5. [Technology Stack](#-technology-stack)
6. [Repository Structure](#-repository-structure)
7. [API Contract Specifications](#-api-contract-specifications)
8. [Drift Classification Matrix](#-drift-classification-matrix)
9. [Installation & Setup](#-installation--setup)
10. [Local Execution Guide](#-local-execution-guide)
11. [Live 3-Scenario Demonstration](#-live-3-scenario-demonstration)
12. [Streamlit Enterprise Dashboard Walkthrough](#-streamlit-enterprise-dashboard-walkthrough)
13. [CI/CD Integration (GitHub Actions)](#-cicd-integration-github-actions)
14. [Automated Test Suite (32 Tests)](#-automated-test-suite-32-tests)
15. [Examiner & Panel Presentation Guide](#-examiner--panel-presentation-guide)
16. [Frequently Asked Questions (Viva / Q&A)](#-frequently-asked-questions-viva--qa)
17. [Limitations & Future Roadmap](#-limitations--future-roadmap)

---

## 📖 Project Abstract

In modern cloud-native architectures, microservices are developed and deployed independently across separate CI/CD pipelines. However, when an upstream **Provider** service (e.g., `User Service`) modifies an API response schema—such as renaming a field, altering a data type, or deleting an attribute—downstream **Consumer** services (e.g., `Order Service`) experience runtime integration failures in production.

This project delivers a **CI-Integrated API Contract Verification Platform** inspired by the Pact consumer-driven contract testing methodology. It:
- Enables consumers to publish formal expectations in a machine-readable contract.
- Automatically validates providers against these contracts in local environments and CI/CD pipelines.
- Accurately classifies changes into **Compatible** vs. **Breaking** drift.
- Automatically **blocks deployment** (fails CI build) when breaking changes are detected.
- Provides an **interactive SaaS-grade Streamlit monitoring dashboard** with telemetry, root-cause diffing, and downloadable audit reports.

---

## 💥 The Core Problem: API Drift & Integration Failures

### The Microservice Release Dilemma
Traditional integration testing requires all dependent services to be deployed simultaneously in a shared staging environment. This approach is:
1. **Slow and Flaky:** Staging environments frequently suffer from configuration drift and transient network issues.
2. **Coupled Deployments:** Teams cannot release microservices independently because they are forced to orchestrate lock-step deployments.
3. **Silent Drift:** A provider team might rename `name` to `full_name` without knowing that five downstream consumer teams rely on `name`. When the provider deploys to production, consumers immediately crash.

```
[ Traditional Failure Mode ]
Developer pushes Provider API change ──> Unit tests pass (isolated)
                                      ──> Provider deploys to Production
                                      ──> Consumer calls Provider
                                      ──> 💥 Runtime KeyError / 500 Server Error
```

---

## 💡 Proposed Solution: Consumer-Driven Contract Testing

**Consumer-Driven Contract (CDC) Testing** reverses the ownership:
1. **The Consumer defines the contract:** The consumer specifies *only the fields, types, and endpoints it actually needs* to perform its function.
2. **The Provider verifies the contract:** Before the provider can deploy, its build pipeline pulls the consumer's contract and replays the requests against the provider code.
3. **Automated Gatekeeper:** If the provider's response fails to satisfy the consumer's expectations, the pipeline immediately blocks the deployment.

```
[ DriftGuard Protection Mode ]
Order Service (Consumer) publishes Pact Contract ──> contracts/orderservice-userservice.json
                                                               │
                                                               ▼
User Service (Provider) runs CI Pipeline ────────────> Verification Engine
                                                               │
                           ┌───────────────────────────────────┴───────────────────────────────────┐
                           ▼                                                                       ▼
             ✅ All Contract Fields Satisfied                                       ❌ Breaking Drift Detected
                           │                                                                       │
                           ▼                                                                       ▼
                 CI Status: PASS (Code Safe)                                      CI Status: FAIL (Build Blocked)
```

---

## 🏛️ System Architecture & Workflow

```
   ┌────────────────────────────────────────────────────────────────────────┐
   │                        DEVELOPER ENVIRONMENT                          │
   │                                                                        │
   │   ┌─────────────────────┐                 ┌────────────────────────┐   │
   │   │    Order Service    │                 │      User Service      │   │
   │   │ (Consumer App :8002)│                 │  (Provider App :8001)  │   │
   │   └──────────┬──────────┘                 └───────────▲────────────┘   │
   └──────────────┼────────────────────────────────────────┼────────────────┘
                  │ Generates Contract                     │ Replays against Provider
                  ▼                                        │
   ┌──────────────────────────────┐                        │
   │       Pact Contract          │                        │
   │ (orderservice-userservice)   │                        │
   └──────────────┬───────────────┘                        │
                  ▼                                        │
   ┌───────────────────────────────────────────────────────┴────────────────┐
   │               DRIFTGUARD CONTRACT VERIFICATION ENGINE                  │
   │                                                                        │
   │  1. HTTP Replay ➔ 2. AST Structure Match ➔ 3. Type Validation          │
   │  4. Drift Classifier (Compatible vs. Breaking)                         │
   └──────────────────────────────────┬─────────────────────────────────────┘
                                      │
            ┌─────────────────────────┴─────────────────────────┐
            ▼                                                   ▼
   ┌─────────────────┐                                 ┌──────────────────┐
   │  CI/CD PIPELINE │                                 │ PERSISTENCE TIER │
   │ (GitHub Actions)│                                 │   (SQLite 3)     │
   │  Exit Code 0/1  │                                 │ VerificationRuns │
   └────────┬────────┘                                 │ BreakingChanges  │
            │                                          └────────┬─────────┘
            ▼                                                   ▼
   Deployment Permitted / Blocked                      ┌──────────────────┐
                                                       │ STREAMLIT SAAS   │
                                                       │    DASHBOARD     │
                                                       │ (Port :8501)     │
                                                       └──────────────────┘
```

---

## 💻 Technology Stack

| Layer | Technology | Version | Purpose in Project |
| :--- | :--- | :--- | :--- |
| **Provider Service** | FastAPI + Uvicorn | 0.111.0 | High-performance asynchronous REST API serving user records. |
| **Consumer Service** | FastAPI + HTTPX | 0.27.0 | Consumer microservice calling User Service with timeouts & retry logic. |
| **Data Validation** | Pydantic v2 | 2.7.1 | Strict schema validation, type safety, and serialization. |
| **Contract Protocol**| Pact Specification | v3.0.0 | Industry standard consumer-driven contract schema. |
| **Platform API** | FastAPI | 0.111.0 | Exposes verification telemetry, history, and metrics to external tools. |
| **Web Dashboard** | Streamlit | 1.35.0 | Interactive executive dashboard, live test lab, and schema diff view. |
| **Persistence** | SQLite + SQLAlchemy | 2.0.30 | Persistent storage for verification runs, change logs, and service registry. |
| **Automation / CI** | GitHub Actions | v4/v5 | Continuous integration workflow automating verification on pull requests. |
| **Containerization**| Docker & Docker Compose | Compose v2 | Multi-container reproducible deployment of services and dashboard. |
| **Testing** | Pytest | 8.2.2 | Automated unit, contract, and live inter-service integration testing (32 tests). |

---

## 📂 Repository Structure

```text
API_Contract_Drift_Prevention/
├── .github/
│   └── workflows/
│       └── contract-verification.yml     # Automated CI/CD pipeline definition
├── contract_platform/
│   ├── backend/
│   │   ├── __init__.py
│   │   └── api.py                       # Platform REST API (:8000)
│   ├── dashboard/
│   │   └── app.py                       # SaaS-style Streamlit web dashboard (:8501)
│   ├── database/
│   │   ├── __init__.py
│   │   └── models.py                    # SQLAlchemy ORM models (Service, Run, Changes)
│   └── verification/
│       ├── __init__.py
│       ├── verify_provider.py           # Core AST comparison & drift verification engine
│       └── breaking_change_demo.py      # End-to-end 3-scenario automated demo script
├── contracts/
│   └── orderservice-userservice.json    # Machine-readable Pact consumer contract
├── docker/
│   └── Dockerfile.dashboard             # Docker build specification for Streamlit UI
├── reports/                             # Generated JSON verification audit reports
│   ├── VER-20261118092454.json
│   └── VER-20261118092518.json
├── services/
│   ├── order_service/                   # API CONSUMER SERVICE
│   │   ├── consumer_contract.py         # Contract generator script
│   │   ├── Dockerfile
│   │   ├── main.py                      # FastAPI consumer app (:8002)
│   │   └── order_service.py             # HTTP client helper
│   ├── user_service/                    # API PROVIDER SERVICE (STANDARD)
│   │   ├── Dockerfile
│   │   └── main.py                      # FastAPI provider app (:8001)
│   ├── user_service_compatible/         # PROVIDER (COMPATIBLE CHANGE v1.1.0)
│   │   └── main.py                      # Adds optional fields (phone, created_at)
│   └── user_service_broken/             # PROVIDER (BREAKING CHANGE v2.0.0)
│       └── main.py                      # Renames id->user_id, drops email
├── tests/
│   ├── contract/
│   │   ├── consumer_test.py             # Contract structure & matching tests
│   │   └── test_consumer_contract.py    # Schema generator assertion tests
│   ├── integration/
│   │   └── test_services.py             # Live inter-service HTTP integration tests
│   └── unit/
│       ├── test_backend_api.py          # Platform REST API tests
│       ├── test_database.py             # SQLAlchemy CRUD & relationship tests
│       └── test_verification.py         # Deep body comparator & classifier tests
├── .env.example                         # Environment configuration template
├── .gitignore                           # Git ignore rules
├── conftest.py                          # Pytest root configuration & path injection
├── docker-compose.yml                   # Container orchestration config
├── requirements.txt                     # Pinned project dependencies
└── README.md                            # Comprehensive project manual
```

---

## 📜 API Contract Specifications

### 1. The Published Contract (`contracts/orderservice-userservice.json`)
The consumer declares that it expects `GET /users/101` to return status `200` with the following minimum required schema:

```json
{
  "consumer": { "name": "OrderService" },
  "provider": { "name": "UserService" },
  "interactions": [
    {
      "description": "a request for user 101",
      "providerState": "User 101 exists",
      "request": {
        "method": "GET",
        "path": "/users/101"
      },
      "response": {
        "status": 200,
        "headers": { "Content-Type": "application/json" },
        "body": {
          "id": 101,
          "name": "Rahul",
          "email": "rahul@example.com"
        }
      }
    }
  ],
  "metadata": {
    "pactSpecification": { "version": "3.0.0" }
  }
}
```

### 2. Provider Endpoints

#### User Service (`Provider :8001`)
* `GET /health` — Service health probe.
* `GET /users/{user_id}` — Returns user record matching contract schema.
* `GET /users` — Returns full list of users.
* `GET /docs` — Interactive OpenAPI/Swagger documentation.

#### Order Service (`Consumer :8002`)
* `GET /health` — Service health probe.
* `GET /orders/{order_id}` — Retrieves internal order data, executes HTTP call to User Service, merges data, and returns consolidated order invoice.
* `GET /docs` — Interactive OpenAPI/Swagger documentation.

---

## ⚖️ Drift Classification Matrix

Our verification engine categorizes API schema modifications into two strict classes:

| Modification Type | Example | Impact on Consumer | Classification | CI Action |
| :--- | :--- | :--- | :---: | :---: |
| **Field Renamed** | `id` ➔ `user_id` | Consumer looks for `id`, encounters `null`/KeyError. | **BREAKING** | 🔴 **FAIL CI** |
| **Field Deleted** | `email` removed from payload | Consumer fails to send invoices/notifications. | **BREAKING** | 🔴 **FAIL CI** |
| **Data Type Altered** | `id: 101` (int) ➔ `id: "101"` (str) | Consumer deserializer raises schema validation error. | **BREAKING** | 🔴 **FAIL CI** |
| **Status Code Changed**| Expected `200`, got `204` or `301` | Consumer error handling triggered unnecessarily. | **BREAKING** | 🔴 **FAIL CI** |
| **Structure Altered** | Flat JSON converted to nested array | Consumer fails to navigate object tree. | **BREAKING** | 🔴 **FAIL CI** |
| **Optional Field Added**| Added `phone: "+91-..."` | Consumer ignores unrecognized fields gracefully. | **COMPATIBLE** | 🟢 **PASS CI** |
| **New Endpoint Added**| Added `POST /users` | Existing consumers only query `GET /users/{id}`. | **COMPATIBLE** | 🟢 **PASS CI** |

---

## ⚙️ Installation & Setup

### Prerequisites
* **Python:** Version 3.10 or higher installed.
* **Pip:** Package installer for Python.
* **Git:** Version control.

### Setup Instructions
```powershell
# 1. Clone the repository
git clone <repository_url>
cd API_Contract_Drift_Prevention

# 2. Create and activate a Python virtual environment
python -m venv venv
.\venv\Scripts\activate

# 3. Install pinned dependencies
pip install -r requirements.txt

# 4. Initialize SQLite Database
python contract_platform/database/models.py
```

---

## 🚀 Local Execution Guide

### Option A: Run Services Individually (Local Machine)

Open separate terminal windows for each component:

#### Terminal 1 — Start User Service (Provider):
```powershell
python services/user_service/main.py
```
*Accessible at:* `http://localhost:8001` | Swagger: `http://localhost:8001/docs`

#### Terminal 2 — Start Order Service (Consumer):
```powershell
python services/order_service/main.py
```
*Accessible at:* `http://localhost:8002` | Swagger: `http://localhost:8002/docs`

#### Terminal 3 — Launch SaaS Streamlit Dashboard:
```powershell
streamlit run contract_platform/dashboard/app.py
```
*Accessible at:* `http://localhost:8501`

#### Terminal 4 (Optional) — Start Platform REST API:
```powershell
uvicorn contract_platform.backend.api:app --port 8000
```
*Accessible at:* `http://localhost:8000/docs`

---

### Option B: Run via Docker Compose

```powershell
# Start all containers in isolated network
docker compose up --build
```
* **User Service:** `http://localhost:8001`
* **Order Service:** `http://localhost:8002`
* **Dashboard:** `http://localhost:8501`

---

## 🧪 Live 3-Scenario Demonstration

We provide an automated verification runner demonstrating the three core scenarios:

```powershell
python contract_platform/verification/breaking_change_demo.py
```

### Scenario 1: Standard API (Compliant)
- **State:** Provider returns exact expected fields: `id: 101`, `name: "Rahul"`, `email: "rahul@example.com"`.
- **Engine Output:**
  ```text
  Verification ID : VER-20261118092506
  Consumer        : OrderService
  Provider        : UserService
  Status          : PASSED
  ----------------------------------------------------------------------
  *** CONTRACT VERIFICATION PASSED — deployment allowed ***
  ```

### Scenario 2: Compatible Change (Additive Evolution)
- **State:** Provider adds non-breaking optional fields: `phone: "+91-9876543210"` and `created_at`.
- **Engine Output:**
  ```text
  Verification ID : VER-20261118092512
  Status          : PASSED
  COMPATIBLE CHANGES:
    1. OPTIONAL_FIELD_ADDED: New field 'phone' added to response (backward compatible)
    2. OPTIONAL_FIELD_ADDED: New field 'created_at' added to response (backward compatible)
  RECOMMENDATIONS:
    - Compatible changes detected. No action required, but consider updating consumer contracts.
  ```

### Scenario 3: Breaking Change (Drift Detected)
- **State:** Provider introduces v2.0 where `id` is renamed to `user_id`, `name` to `full_name`, and `email` is dropped.
- **Engine Output:**
  ```text
  Verification ID : VER-20261118092518
  Status          : FAILED
  BREAKING CHANGES:
    1. [CRITICAL] REQUIRED_FIELD_REMOVED: Endpoint /users/101 - Field 'id' is missing
    2. [CRITICAL] REQUIRED_FIELD_REMOVED: Endpoint /users/101 - Field 'name' is missing
    3. [CRITICAL] REQUIRED_FIELD_REMOVED: Endpoint /users/101 - Field 'email' is missing
  RECOMMENDATIONS:
    - Maintain backward compatibility or coordinate consumer contract update before deployment.
  *** CONTRACT VERIFICATION FAILED — CI should block deployment (Exit Code 1) ***
  ```

---

## 🖥️ Streamlit Enterprise Dashboard Walkthrough

Launch the dashboard via:
```powershell
streamlit run contract_platform/dashboard/app.py
```

### Dashboard Feature Highlights:

1. **🛡️ Live Microservice Health Prober (Top Bar)**:
   - Queries `http://localhost:8001/health` and `http://localhost:8002/health` in real-time.
   - Visually indicates if Provider or Consumer is `ONLINE`, `OFFLINE`, or `DEGRADED`.

2. **📊 Executive Overview**:
   - High-level telemetry: Total verification executions, overall pass rate gauge, prevented drift incidents, and service counts.
   - Interactive verification frequency chart.

3. **⚡ Live Interactive Test Lab**:
   - Execute verification tests **directly from the web UI** without touching the terminal!
   - 1-Click buttons to trigger Standard, Compatible, or Breaking scenario tests with live progress spinners.

4. **🔍 Contract & Schema Structural Diff Inspector**:
   - Inspect the raw JSON contract side-by-side with an interactive comparison matrix:
     - `Consumer Expectation` vs `Provider Reality` with color-coded diff badges.

5. **🔗 Services & Topology**:
   - Visual architectural diagram showing HTTP request-response flow and the Pact verification gatekeeper.

6. **📜 Verification Audit Trail**:
   - Tabular history of all verification executions stored in the SQLite database.

7. **⚠️ Root-Cause Drift Analysis & Remediation**:
   - Detailed inspection cards for each detected breaking change with automated engineering recommendations (e.g., deprecation windows, field aliasing).

8. **📄 Audit Reports**:
   - Interactive report viewer with one-click **"📥 Download JSON Report"** button for audit compliance.

---

## 🔄 CI/CD Integration (GitHub Actions)

The repository includes a production-ready CI workflow in [`.github/workflows/contract-verification.yml`](.github/workflows/contract-verification.yml).

### The CI Pipeline Workflow:
1. **Trigger:** Fires on any `push` or `pull_request` to `main`, `master`, or `develop`.
2. **Setup:** Spins up an `ubuntu-latest` container with Python 3.10 and installs dependencies.
3. **Unit Tests:** Executes `pytest tests/unit/` to verify internal business logic.
4. **Contract Generation:** Executes `consumer_contract.py` to ensure contract validity.
5. **Provider Execution:** Launches the provider service in background daemon mode.
6. **Contract Verification:** Executes the verification engine against the running provider:
   - **Compatible Change:** Returns `exit 0` ➔ **Pipeline Passes Green ✅**
   - **Breaking Change:** Returns `exit 1` ➔ **Pipeline Fails Red ❌** (Deployment Blocked).

---

## 🧪 Automated Test Suite (32 Tests)

Run the entire test suite with:
```powershell
pytest tests/ -v
```

### Complete Test Coverage Breakdown:

| Test Module | Suite Focus | Tests | Status |
| :--- | :--- | :---: | :---: |
| `tests/unit/test_verification.py` | AST comparator, type checks, missing field detector | 6 | ✅ PASSED |
| `tests/unit/test_database.py` | SQLite ORM models, relations, cascading saves | 4 | ✅ PASSED |
| `tests/unit/test_backend_api.py` | Platform REST endpoints, stats, query filters | 6 | ✅ PASSED |
| `tests/contract/consumer_test.py` | Pact contract assertions & mock matchers | 4 | ✅ PASSED |
| `tests/contract/test_consumer_contract.py` | Contract generation integrity & required keys | 4 | ✅ PASSED |
| `tests/integration/test_services.py` | Live HTTP inter-service calls & provider verification | 8 | ✅ PASSED |
| **Total** | **Comprehensive End-to-End Test Suite** | **32** | **✅ 100% PASS** |

---

## 🎓 Examiner & Panel Presentation Guide

When presenting this project to your evaluation panel, follow this recommended 5-minute flow:

### 1. Introduce the Problem (1 Minute)
> *"In microservice architectures, services deploy independently. If Team A changes an API field without coordinating, Team B's service crashes in production. My project implements an automated **Consumer-Driven Contract Testing Platform** to detect drift and block breaking changes in CI."*

### 2. Demonstrate the 3 Scenarios in Terminal (2 Minutes)
Execute:
```powershell
python contract_platform/verification/breaking_change_demo.py
```
- **Point out Test 1:** Shows normal match (`PASSED`).
- **Point out Test 2:** Shows backward-compatible change (`PASSED` with optional fields).
- **Point out Test 3:** Shows critical field removal (`FAILED` — CI blocks deployment).

### 3. Demonstrate the Live Dashboard (1.5 Minutes)
Execute:
```powershell
streamlit run contract_platform/dashboard/app.py
```
- Show the **Health Prober** in the top bar.
- Go to **⚡ Interactive Test Lab** and click the **"🚨 Test Breaking Change"** button to show live web execution.
- Open **🔍 Contract & Schema Diff** to show the side-by-side comparison table.
- Open **📄 Audit Reports** and download a compliance JSON report.

### 4. Conclude with Automated Test Proof (30 Seconds)
Execute:
```powershell
pytest tests/ -v
```
Show all 32 tests passing across unit, contract, and live integration layers.

---

## ❓ Frequently Asked Questions (Viva / Q&A)

#### Q1: Why use Consumer-Driven Contracts instead of OpenAPI / Swagger?
> **Answer:** OpenAPI specifies what the provider *can* do, but doesn't tell you which fields specific consumers *actually use*. A provider might deprecate a field that no one uses (safe), or change a field that critical consumers depend on (unsafe). Consumer-driven contracts tell the provider exactly which fields are required by active consumers.

#### Q2: How does this prevent production downtime?
> **Answer:** By integrating into the provider's CI/CD pipeline. When a developer makes a breaking API change and creates a Pull Request, the verification gate fails (exit code 1). GitHub Actions blocks the PR from merging, preventing the breaking change from ever reaching production.

#### Q3: What is the difference between Breaking and Compatible changes?
> **Answer:** 
> - **Compatible:** Adding an optional response field or adding a new endpoint. Existing consumers ignore unknown fields and continue operating.
> - **Breaking:** Renaming or deleting an existing field, changing a data type (e.g. integer to string), or altering HTTP status codes. This crashes consumer deserialization logic.

#### Q4: How is this tested in this project?
> **Answer:** We have 32 automated tests covering unit logic (schema comparison, database persistence), contract integrity (Pact v3 schema compliance), and integration tests (spinning up real FastAPI instances and executing inter-service HTTP requests).

---

## 🔮 Limitations & Future Roadmap

### Current MVP Scope
- Supports JSON REST APIs over HTTP.
- Demonstrates 1 Consumer (`Order Service`) to 1 Provider (`User Service`).
- Uses local file-based SQLite database for audit persistence.

### Future Enhancements
1. **Centralized Pact Broker Integration:** Publishing contracts to a remote Pactflow/Pact Broker server for multi-team federated contract sharing.
2. **Multi-Consumer Matrix:** Verification against dozens of consumers simultaneously with consumer version tagging.
3. **GraphQL & gRPC Contracts:** Extending drift analysis to Protobuf definitions and GraphQL query schemas.
4. **Slack / Webhook Alerts:** Instant notifications to consumer teams when compatible or deprecated changes are introduced.

---

## 📄 License
This project is open-source and available under the [MIT License](LICENSE).
