# PROJECT DOCUMENTATION & TECHNICAL REPORT
## API Contract Drift Detection and Prevention for Independently Deployed Microservices

---

**Project Title:** API Contract Drift Detection and Prevention for Independently Deployed Microservices  
**Domain:** Cloud-Native Architecture, Distributed Systems, DevOps, Automated Quality Assurance  
**Target Environment:** Microservices CI/CD Pipelines (FastAPI, Pact, GitHub Actions, Streamlit, SQLite)  
**Document Type:** Formal Project Report & Evaluation Defense Dossier  

---

## 📑 TABLE OF CONTENTS
1. [Executive Summary](#executive-summary)
2. [Chapter 1: Problem Statement & Motivation](#chapter-1-problem-statement--motivation)
3. [Chapter 2: Theoretical Foundation](#chapter-2-theoretical-foundation)
4. [Chapter 3: System Architecture & Design](#chapter-3-system-architecture--design)
5. [Chapter 4: Core Module Specifications](#chapter-4-core-module-specifications)
6. [Chapter 5: Complete Step-by-Step Execution Manual](#chapter-5-complete-step-by-step-execution-manual)
7. [Chapter 6: Comprehensive Test Suite & Catalog (All 32 Tests)](#chapter-6-comprehensive-test-suite--catalog-all-32-tests)
8. [Chapter 7: Live 3-Scenario Verification Demonstration](#chapter-7-live-3-scenario-verification-demonstration)
9. [Chapter 8: Panel Viva & Evaluation Defense (Q&A)](#chapter-8-panel-viva--evaluation-defense-qa)
10. [Chapter 9: Conclusion & Future Extensions](#chapter-9-conclusion--future-extensions)

---

## EXECUTIVE SUMMARY

Modern cloud enterprise applications are increasingly designed as decentralized microservices released independently by autonomous engineering teams. While this architecture maximizes release velocity, it introduces a severe reliability challenge known as **API Contract Drift**: when an upstream service provider alters an API response schema (e.g., modifying property names, deleting attributes, or altering data types), downstream consumer services fail unexpectedly at runtime in production.

This project implements a complete, automated **CI-Integrated API Contract Verification Platform**. Inspired by consumer-driven contract testing (Pact specification), the platform enables consumers to codify their operational requirements into formal machine-readable contracts. During continuous integration builds, the platform’s verification engine replays contract expectations against the provider, executes deep structural AST comparison, classifies schema mutations into **Compatible** vs. **Breaking** changes, and automatically halts the deployment pipeline upon detecting breaking changes. A companion **Streamlit SaaS Dashboard** delivers real-time telemetry, visual schema diffing, root-cause remediation guidance, and downloadable compliance audit trails.

---

## CHAPTER 1: PROBLEM STATEMENT & MOTIVATION

### 1.1 The Microservice Release Dilemma
In monolithic software, compile-time type checkers ensure that calling code matches the signature of the called method. In distributed microservice architectures, this compile-time safety net disappears:
- Services are written in different languages and hosted in separate repositories.
- Services communicate over network boundaries using serialized JSON over HTTP.
- Releases occur asynchronously without global synchronization.

### 1.2 The Failure Mode: Uncoordinated Schema Evolution
When a developer on the provider team updates a data model:
1. They test their service in isolation. All internal unit and integration tests pass.
2. They push code to production.
3. Downstream consumer services expecting the legacy field names immediately encounter `KeyError`, null-pointer exceptions, or deserialization failures.
4. Cascading outages propagate across the microservices ecosystem.

### 1.3 Why Traditional Solutions Are Insufficient
| Traditional Approach | Core Limitation |
| :--- | :--- |
| **End-to-End (E2E) Staging Tests** | Requires orchestrating all microservices simultaneously; slow, brittle, expensive, and subject to transient network failures. |
| **OpenAPI / Swagger Schemas** | Provider-centric; specifies what the provider *can* return, but cannot identify which specific fields downstream consumers *depend upon*. |
| **Manual Release Coordination** | Unscalable across dozens of cross-functional teams; prone to human error and communication breakdowns. |

---

## CHAPTER 2: THEORETICAL FOUNDATION

### 2.1 Consumer-Driven Contract (CDC) Testing
In Consumer-Driven Contract testing, the consumer service dictates the verification requirements. Rather than forcing consumers to adapt to arbitrary provider changes:
1. The **Consumer** records an interaction specification defining the endpoints, request parameters, expected HTTP response codes, and the subset of payload attributes it consumes.
2. The **Provider** must prove compatibility against this contract before any new version can be deployed.

### 2.2 Drift Classification Theory
Our platform establishes mathematical rules for API schema evolution:

$$\text{Drift Status} = \begin{cases} 
\text{COMPATIBLE}, & \text{if } \forall f \in \text{Required}_{\text{consumer}}, f \in \text{Payload}_{\text{provider}} \land \text{Type}(f_{\text{provider}}) = \text{Type}(f_{\text{consumer}}) \\
\text{BREAKING}, & \text{otherwise}
\end{cases}$$

- **Compatible Change (Additive):** Introducing optional fields, adding new endpoints, or appending non-breaking metadata.
- **Breaking Change (Subtractive or Mutative):** Deleting fields, renaming fields, altering data types (e.g., integer to string), changing HTTP status codes, or mutating the JSON root structure.

---

## CHAPTER 3: SYSTEM ARCHITECTURE & DESIGN

```
┌────────────────────────────────────────────────────────────────────────┐
│                        MICROSERVICES LAYER                             │
│                                                                        │
│   ┌──────────────────────────┐            HTTP GET /users/101          │
│   │   Order Service          │ ────────────────────────────────────┐   │
│   │   (API Consumer :8002)   │ <────────────────────────────────┐  │   │
│   └─────────────┬────────────┘     { id, name, email }          │  │   │
└─────────────────┼───────────────────────────────────────────────┼──┼───┘
                  │                                               │  │
                  ▼ Published Contract                            │  │
   ┌──────────────────────────────┐                               │  │
   │       Pact Contract          │                               │  │
   │ (orderservice-userservice)   │                               │  │
   └──────────────┬───────────────┘                               │  │
                  │                                               │  │
                  ▼                                               ▼  │
┌─────────────────────────────────────────────────────────────────┴──┴───┐
│               DRIFTGUARD CONTRACT VERIFICATION ENGINE                  │
│                                                                        │
│   1. Replay Engine       ➔ Executes live HTTP calls                    │
│   2. AST Comparator      ➔ Deep JSON node & type comparison            │
│   3. Drift Classifier    ➔ Partitions changes: Breaking vs. Compatible │
│   4. Enforcement Gate    ➔ Exit 0 (Pass) vs. Exit 1 (Block CI)         │
└─────────────────┬──────────────────────────────────────────────────────┘
                  │
                  ▼ Persists Runs & Changes
┌────────────────────────────────────────────────────────────────────────┐
│                        DATA & PRESENTATION LAYER                       │
│                                                                        │
│   ┌──────────────────────────┐          ┌──────────────────────────┐   │
│   │   SQLite Database        │          │   Streamlit SaaS Web UI  │   │
│   │   - VerificationRuns     │ ───────> │   - Telemetry Overview   │   │
│   │   - BreakingChanges      │          │   - Interactive Lab      │   │
│   │   - Service Registry     │          │   - Schema Diff View     │   │
│   └──────────────────────────┘          └──────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
```

---

## CHAPTER 4: CORE MODULE SPECIFICATIONS

### 4.1 Microservice Implementation
- **User Service (`services/user_service/main.py`):**
  - Acts as the API Provider running on port `8001`.
  - Exposes `GET /health`, `GET /users/{user_id}`, and `GET /users`.
  - Implements Pydantic response models ensuring strict type adherence.
  - Provides interactive Swagger documentation at `/docs`.
- **Order Service (`services/order_service/main.py`):**
  - Acts as the API Consumer running on port `8002`.
  - Exposes `GET /orders/{order_id}` and `GET /health`.
  - Calls User Service asynchronously via `httpx.AsyncClient` with 5.0s timeout and connection error handling.
  - Merges internal order data with upstream user data.

### 4.2 Consumer Contract Generator (`services/order_service/consumer_contract.py`)
- Programmatically defines interaction expectations according to Pact v3 specification.
- Generates `contracts/orderservice-userservice.json`, specifying expected request path (`/users/101`), method (`GET`), status (`200`), and required attributes (`id`, `name`, `email`).

### 4.3 Verification & Comparison Engine (`contract_platform/verification/verify_provider.py`)
- **Interaction Replayer:** Sends HTTP requests to the live provider endpoint.
- **Deep AST Comparator (`compare_bodies`):** Recursively traverses expected vs. actual JSON trees, detecting:
  - Missing keys (`REQUIRED_FIELD_REMOVED`).
  - Extraneous keys (`OPTIONAL_FIELD_ADDED`).
  - Primitive type mismatches (`FIELD_TYPE_CHANGED`).
  - Structure alterations (`RESPONSE_STRUCTURE_CHANGED`).
- **Reporting & Persistence:** Writes formatted JSON reports to `reports/` and commits execution audit trails to `contract_platform.db`.

### 4.4 Automated CI/CD Pipeline (`.github/workflows/contract-verification.yml`)
- Automated GitHub Actions workflow triggered on push/PR.
- Installs dependencies, runs unit tests, generates contracts, spins up the provider in background mode, and executes verification.
- **Enforcement:** If verification fails, the script exits with code `1`, causing the CI check to fail and blocking pull request merges.

---

## CHAPTER 5: COMPLETE STEP-BY-STEP EXECUTION MANUAL

### 5.1 Step 1: Running the User Service (API Provider)
The User Service provides customer records over REST endpoints.

```powershell
# Open a terminal and run:
python services/user_service/main.py
```
* **Output in Terminal:** `Uvicorn running on http://0.0.0.0:8001 (Press CTRL+C to quit)`
* **Key URLs to inspect in your browser:**
  - **Root Info:** `http://localhost:8001/`
  - **Health Probe:** `http://localhost:8001/health`
  - **Single User Endpoint:** `http://localhost:8001/users/101`
  - **Swagger Interactive UI:** `http://localhost:8001/docs`

**Sample User Service Output (`GET /users/101`):**
```json
{
  "id": 101,
  "name": "Rahul",
  "email": "rahul@example.com"
}
```

---

### 5.2 Step 2: Running the Order Service (API Consumer)
The Order Service is the consumer. It retrieves orders and dynamically queries the User Service over HTTP to merge customer identity into the invoice.

```powershell
# Open a second terminal and run:
python services/order_service/main.py
```
* **Output in Terminal:** `Uvicorn running on http://0.0.0.0:8002 (Press CTRL+C to quit)`
* **Key URLs to inspect in your browser:**
  - **Root Info:** `http://localhost:8002/`
  - **Health Probe:** `http://localhost:8002/health`
  - **Integrated Order Endpoint:** `http://localhost:8002/orders/5001`
  - **Swagger Interactive UI:** `http://localhost:8002/docs`

**Sample Order Service Output (`GET /orders/5001`):**
```json
{
  "order_id": 5001,
  "product": "Laptop",
  "quantity": 1,
  "user": {
    "id": 101,
    "name": "Rahul",
    "email": "rahul@example.com"
  }
}
```
*(Notice how the `user` object inside the order was retrieved live over HTTP from the User Service).*

---

### 5.3 Step 3: Running the Streamlit SaaS Dashboard
The dashboard provides visual telemetry, microservice health indicators, interactive verification buttons, and audit trail reports.

```powershell
# Open a third terminal and run:
streamlit run contract_platform/dashboard/app.py
```
* **URL:** Automatically launches at **`http://localhost:8501`**
* **Key Features on Display:**
  1. **Top Bar Health Prober:** Detects whether User Service (:8001) and Order Service (:8002) are `ONLINE`.
  2. **Executive Overview:** Real-time KPI counters (Verifications, Pass Rate %, Prevented Drift Incidents).
  3. **Interactive Test Lab:** 3 buttons to trigger Standard, Compatible, or Breaking verification live in the browser.
  4. **Contract & Schema Diff:** Visual matrix showing Consumer Expectation vs Provider Payload.
  5. **Breaking Changes & Drift:** Root-cause explanation with remediation suggestions.
  6. **Audit Reports:** One-click **"Download JSON Report"** button.

---

### 5.4 Step 4: Running the Platform REST API (Optional)
The platform backend exposes verification history and telemetry for external integrations.

```powershell
# Run backend API:
uvicorn contract_platform.backend.api:app --port 8000
```
* **Interactive API Docs:** `http://localhost:8000/docs`
* **Endpoints:** `/api/services`, `/api/verifications`, `/api/breaking-changes`, `/api/stats`.

---

## CHAPTER 6: COMPREHENSIVE TEST SUITE & CATALOG (ALL 32 TESTS)

Execute all 32 automated tests with:
```powershell
pytest tests/ -v
```

### 6.1 Unit Tests — Verification Engine (`tests/unit/test_verification.py`)
1. `test_identical_bodies_pass`: Asserts that when provider matches consumer payload 100%, 0 breaking changes are reported.
2. `test_missing_field_detected`: Asserts that omitting a required field (e.g. `email`) triggers `REQUIRED_FIELD_REMOVED`.
3. `test_extra_field_is_compatible`: Asserts that adding an unrequested field (e.g. `phone`) is classified as non-breaking `OPTIONAL_FIELD_ADDED`.
4. `test_type_change_detected`: Asserts that mutating a data type (e.g. `id: 1` ➔ `id: "one"`) triggers `FIELD_TYPE_CHANGED`.
5. `test_structure_change_detected`: Asserts that altering an object to a primitive string triggers `RESPONSE_STRUCTURE_CHANGED`.
6. `test_multiple_breaking_changes`: Asserts that simultaneous deletions and renames are all captured in a single execution without early exit.

### 6.2 Unit Tests — Database Models (`tests/unit/test_database.py`)
7. `test_create_service`: Verifies registering provider/consumer services into SQLite via SQLAlchemy.
8. `test_create_verification_run`: Verifies storing execution ID, timestamp, and status.
9. `test_create_breaking_change`: Verifies saving detailed drift violations linked to a run.
10. `test_verification_run_relationship`: Verifies relational foreign key cascades from verification runs to breaking change items.

### 6.3 Unit Tests — Platform REST API (`tests/unit/test_backend_api.py`)
11. `test_backend_health`: Verifies `/health` returns status `ok`.
12. `test_list_services`: Verifies `/api/services` returns registered services.
13. `test_list_verifications`: Verifies `/api/verifications` lists historical runs.
14. `test_get_verification_by_id`: Verifies `/api/verifications/{id}` retrieves specific run details.
15. `test_get_nonexistent_verification`: Verifies non-existent IDs return HTTP 404.
16. `test_get_stats`: Verifies `/api/stats` computes total verifications, pass counts, and pass percentages.

### 6.4 Contract Tests — Consumer Contract Specifications (`tests/contract/`)
17. `test_contract_is_generated`: Confirms `consumer_contract.py` outputs a valid file.
18. `test_contract_defines_expected_body`: Confirms the contract requires `id`, `name`, and `email`.
19. `test_matching_body_passes`: Confirms consumer expectations pass when provider matches.
20. `test_missing_field_breaks_contract`: Confirms missing fields fail contract satisfaction.
21. `test_contract_generation`: Validates generation path and Pact schema headers.
22. `test_contract_has_required_fields`: Asserts all mandatory keys exist in the contract schema.
23. `test_contract_specifies_endpoints`: Confirms the contract targets `/users/{user_id}`.
24. `test_contract_specifies_methods`: Confirms the contract enforces HTTP `GET`.

### 6.5 Integration Tests — Live Services & Inter-Service HTTP (`tests/integration/test_services.py`)
25. `test_health`: Spins up real User Service (:8011) and asserts 200 OK.
26. `test_get_user`: Calls `GET /users/101` on live User Service and validates JSON fields.
27. `test_user_not_found`: Asserts calling `/users/999` returns HTTP 404.
28. `test_get_user_response_structure`: Asserts types of returned user fields match expectations.
29. `test_order_service_health`: Spins up real Order Service (:8012) and asserts health.
30. `test_order_service_fetches_user_successfully`: Executes the **real integration call**: Order Service (:8012) calls User Service (:8011) over HTTP, combines order and user data, and returns 200 OK with combined payload.
31. `test_order_not_found`: Asserts invalid order ID returns HTTP 404.
32. `test_normal_verification_passes`: Replays the Pact contract against the live User Service instance and confirms overall status `PASSED`.

---

## CHAPTER 7: LIVE 3-SCENARIO VERIFICATION DEMONSTRATION

Run the automated three-scenario demonstration script:
```powershell
python contract_platform/verification/breaking_change_demo.py
```

### Scenario 1: Standard API (Compliant)
- **Input:** Standard User Service providing `id`, `name`, `email`.
- **Output:**
  ```text
  Verification ID : VER-20261118104652
  Status          : PASSED
  *** CONTRACT VERIFICATION PASSED — deployment allowed ***
  ```

### Scenario 2: Additive Evolution (Compatible Drift)
- **Input:** User Service adding optional attributes `phone: "+91-9876543210"` and `created_at`.
- **Output:**
  ```text
  Verification ID : VER-20261118104658
  Status          : PASSED
  COMPATIBLE CHANGES:
    1. OPTIONAL_FIELD_ADDED: New field 'phone' added to response (backward compatible)
    2. OPTIONAL_FIELD_ADDED: New field 'created_at' added to response (backward compatible)
  ```

### Scenario 3: Destructive Drift (Breaking Change Detection)
- **Input:** User Service v2.0 renames `id` ➔ `user_id`, `name` ➔ `full_name`, and drops `email`.
- **Output:**
  ```text
  Verification ID : VER-20261118104704
  Status          : FAILED
  BREAKING CHANGES:
    1. [CRITICAL] REQUIRED_FIELD_REMOVED: Endpoint /users/101 - Field 'id' is missing
    2. [CRITICAL] REQUIRED_FIELD_REMOVED: Endpoint /users/101 - Field 'name' is missing
    3. [CRITICAL] REQUIRED_FIELD_REMOVED: Endpoint /users/101 - Field 'email' is missing
  *** CONTRACT VERIFICATION FAILED — CI should block deployment (Exit Code 1) ***
  ```

---

## CHAPTER 8: PANEL VIVA & EVALUATION DEFENSE (Q&A)

### Q1: What makes your project different from standard Swagger / OpenAPI validation?
**Answer:** OpenAPI documentation is provider-centric—it describes everything a provider *can* do, but has no knowledge of what consumers *actually use*. If a provider deprecates a field, OpenAPI won't know if any service breaks. Consumer-Driven Contract Testing specifies what active consumers *require*. If a provider alters a field consumed by Order Service, our verification engine catches the incompatibility immediately.

### Q2: Why is Pact contract testing superior to traditional staging integration tests?
**Answer:** End-to-end tests in staging environments require spinning up the entire microservice fleet, creating high maintenance costs, slow execution times, and flaky network failures. Contract testing decouples microservices: the consumer and provider can be tested in complete isolation against a shared contract file, executing in milliseconds without shared environments.

### Q3: How does the platform fail the CI/CD pipeline?
**Answer:** The verification script evaluates the overall compatibility status. If any breaking change is detected (`overall_status == 'FAILED'`), the Python process exits with status code `1` (`sys.exit(1)`). In Unix/Linux and GitHub Actions runners, any non-zero exit code halts the workflow and marks the CI check as failed, preventing code from merging or deploying.

### Q4: How are compatible changes distinguished from breaking changes?
**Answer:** Our deep AST comparator checks two directions:
- Keys present in the contract but missing in the provider response = **BREAKING** (consumer will crash).
- Keys present in the provider response but absent from the contract = **COMPATIBLE** (consumer will safely ignore extra fields).
- Keys present in both but with mismatched primitive types = **BREAKING**.

### Q5: What database is used, and what does it store?
**Answer:** We utilize SQLite with SQLAlchemy ORM for lightweight, zero-dependency persistence. It stores:
1. `services`: Metadata, base URLs, and API versions.
2. `contracts`: Consumer-provider bindings and file paths.
3. `verification_runs`: Execution IDs, timestamps, pass/fail status, and report references.
4. `breaking_changes`: Detailed violation records (change type, affected endpoint, severity, remediation advice).

---

## CHAPTER 9: CONCLUSION & FUTURE EXTENSIONS

### 9.1 Conclusion
The **API Contract Drift Detection and Prevention Platform** successfully demonstrates how automated consumer-driven contract testing eliminates integration failures in independently deployed microservices. By shifting compatibility verification left into the CI/CD pipeline, development teams gain the confidence to release microservices autonomously without fear of breaking upstream or downstream dependencies.

### 9.2 Future Roadmap
1. **Centralized Pact Broker Integration:** Publishing contracts to a remote Pactflow/Pact Broker server for cross-repository federation.
2. **Multi-Consumer Verification:** Validating a single provider against dozens of diverse consumer contracts concurrently.
3. **GraphQL & gRPC Compatibility:** Extending AST diffing logic to Protobuf schemas and GraphQL query documents.
4. **Automated Consumer Notification:** Webhooks that alert consumer teams when non-breaking optional fields are added or when deprecation notices are issued.
