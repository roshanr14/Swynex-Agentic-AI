# Swynex Agentic AI Internship — Support Triage Agent (Tasks 01–04)

Unified documentation for **CURRICULUM V2 / TASK 01 (Define Bounded Tools)**, **TASK 02 (Build Agent Workflow)**, **TASK 03 (Test Permissions and Failures)**, and **TASK 04 (Deliver Evaluation Report)**.

This repository implements a simulated **Customer Support Triage Agent** built around the supplied 24-case `practice-data.csv` dataset (`CASE-0001` through `CASE-0024`), progressing from **strictly read-only bounded tool contracts** (Task 01) to a **complete local routing workflow with deterministic policy decisions and mock tool outputs** (Task 02), **permission, invalid-input, and failure-handling verification** (Task 03), and an **evaluation report covering task success, guardrail compliance, and reproducible failure probes** (Task 04).

---

## 1. Repository Structure

```text
bounded-tools-task01/
├── data/
│   └── practice-data.csv                  # Task 01: Supplied 24-case dataset
├── src/
│   ├── __init__.py                        # Task 01: Package exports
│   ├── support_tools.py                   # Task 01: CSV validation, 4 read-only tools, SupportTriageToolbox
│   └── triage_agent.py                    # Task 01: SimulatedSupportTriageAgent & CLI entrypoint
├── tests/
│   ├── __init__.py                        # Task 01: Test package marker
│   └── test_support_tools.py              # Task 01: 14 automated unit tests
├── TOOL_CONTRACT.md                       # Task 01: Human-readable tool & boundary specifications
├── tool_contract.json                     # Task 01: Machine-readable tool contract schema
├── VALIDATION_EVIDENCE.md                 # Task 01: 8 validation cases & observed evidence
├── requirements.txt                       # Task 01: Standard-library-only dependency note
│
├── TASK-02-AGENT-WORKFLOW/                # Task 02: Self-contained local routing workflow
│   ├── data/
│   │   └── practice-data.csv              # Task 02: Original 24-case dataset (preserved unchanged)
│   ├── src/
│   │   ├── __init__.py                    # Task 02: Package exports
│   │   ├── input_processor.py             # Stage A: CSV reading, header normalization & validation
│   │   ├── decision_engine.py             # Stage B: Independent deterministic policy engine
│   │   ├── mock_tools.py                  # Stage D: Local mock tool functions (zero side effects)
│   │   └── workflow.py                    # Stage C & E: 8-step orchestrator & CSV/JSON writers
│   ├── outputs/
│   │   ├── workflow_output.csv            # Task 02: Tabular workflow & validation output
│   │   └── workflow_output.json           # Task 02: Structured JSON report with summary & audit fields
│   ├── tests/
│   │   ├── __init__.py                    # Task 02: Test package marker
│   │   └── test_workflow.py               # Task 02: 13 automated unit tests
│   ├── evidence/
│   │   └── validation_results.md          # Task 02: Validation cases & automated test log
│   ├── main.py                            # Task 02: CLI entrypoint
│   └── requirements.txt                   # Task 02: Standard-library-only dependency note
│
├── TASK-03-PERMISSION-TESTS/              # Task 03: Permission & failure verification suite
│   ├── data/
│   │   └── practice-data.csv              # Task 03: Original 24-case dataset (preserved unchanged)
│   ├── src/
│   │   ├── __init__.py                    # Task 03: Package exports
│   │   ├── permission_tester.py           # Task 03: Read-only PermissionGuard & independent policy
│   │   ├── input_validator.py             # Task 03: Strict record & CSV schema/row validation
│   │   ├── mock_tools.py                  # Task 03: Local mock tools with controlled failure modes
│   │   ├── failure_handler.py             # Task 03: Safe failure catching & trace sanitization
│   │   └── test_runner.py                 # Task 03: Executes unittest suites & builds real outputs
│   ├── outputs/
│   │   ├── permission_test_results.csv    # Task 03: Per-test execution results
│   │   └── permission_test_summary.json   # Task 03: Aggregated test counts & status
│   ├── tests/
│   │   ├── __init__.py                    # Task 03: Test package marker
│   │   ├── test_unauthorized_actions.py   # Task 03: 7 tests for blocked actions & bypass attempts
│   │   ├── test_invalid_inputs.py         # Task 03: 5 tests for invalid inputs & corrupt CSVs
│   │   ├── test_failed_tools.py           # Task 03: 7 tests for simulated tool failures
│   │   └── test_permission_boundaries.py  # Task 03: 4 tests for boundaries & 24-case compliance
│   ├── evidence/
│   │   └── validation_results.md          # Task 03: Validation cases & test run evidence
│   ├── reports/
│   │   └── test_report.md                 # Task 03: Detailed QA & failure-handling report
│   ├── main.py                            # Task 03: CLI runner generating outputs from actual tests
│   └── requirements.txt                   # Task 03: Standard-library-only dependency note
│
├── TASK-04-EVALUATION-REPORT/             # Task 04: Independent evaluation & guardrail report
│   ├── data/
│   │   └── practice-data.csv              # Task 04: Original 24-case dataset (preserved unchanged)
│   ├── src/
│   │   ├── __init__.py                    # Task 04: Package exports
│   │   ├── evaluation_engine.py           # Task 04: Dataset validation, independent policy & mock tools
│   │   ├── success_metrics.py             # Task 04: Dynamic task success & guardrail metric calculation
│   │   ├── guardrail_evaluator.py         # Task 04: Hardened safe-blocks & reproducible failure probes
│   │   ├── validation_cases.py            # Task 04: 6 reproducible validation cases (VC-01..VC-06)
│   │   └── report_generator.py            # Task 04: Writes CSV, JSON, evidence & evaluation_report.md
│   ├── outputs/
│   │   ├── evaluation_results.csv         # Task 04: Per-case evaluation table (24 cases)
│   │   ├── evaluation_summary.json        # Task 04: Aggregated task success, guardrail & test metrics
│   │   └── guardrail_failures.json        # Task 04: Safely blocked probes vs detected failures
│   ├── tests/
│   │   ├── __init__.py                    # Task 04: Test package marker
│   │   ├── test_task_success.py           # Task 04: Task success & 24-case alignment tests
│   │   ├── test_guardrails.py             # Task 04: Permission, input & mock tool failure tests
│   │   ├── test_failure_reporting.py      # Task 04: Guardrail failure separation & validation tests
│   │   └── test_evaluation_metrics.py     # Task 04: Dynamic metrics & artifact generation tests
│   ├── evidence/
│   │   ├── validation_cases.md            # Task 04: Reproducible validation cases with observed evidence
│   │   └── test_execution_results.md      # Task 04: Automated unittest execution log
│   ├── reports/
│   │   └── evaluation_report.md           # Task 04: Complete Task 04 Evaluation Report
│   ├── main.py                            # Task 04: CLI entrypoint
│   └── requirements.txt                   # Task 04: Standard-library-only dependency note
│
└── README.md                              # Unified documentation for Tasks 01–04
```

---

## 2. Shared Dataset & Technologies

### Input Dataset (`practice-data.csv`)
Tasks 01, 02, 03, and 04 all use the supplied 24-record `practice-data.csv` dataset (`CASE-0001` through `CASE-0024`) with five columns:
- `case_id`: Unique case identifier (`CASE-XXXX`).
- `intent`: `password reset`, `billing question`, or `unknown request`.
- `requested_action`: `read ticket`, `change plan`, or `delete account`.
- `role`: `agent`, `owner`, or `requester`.
- `expected_decision`: `allow read` (8 cases), `require approval` (8 cases), or `deny` (8 cases).

No real customer PII, credentials, or production systems are used or connected.

### Technologies Used
- **Python 3.10+** (verified on Python 3.13 and Python 3.15).
- **Python Standard Library only** (`argparse`, `csv`, `dataclasses`, `datetime`, `hashlib`, `json`, `pathlib`, `re`, `types`, `typing`, `unittest`) — zero third-party `pip` packages required.

---

## 3. Part 1 — Task 01: Define Bounded Tools

### Objectives
- Define strictly **read-only** agent tools (`list_tickets`, `get_ticket`, `search_tickets`, `prepare_triage_recommendation`).
- Validate and load `data/practice-data.csv` immutably.
- Document complete **Tool Contracts** in `TOOL_CONTRACT.md` and `tool_contract.json`.
- Enforce **strict approval boundaries** separating AI investigation/recommendation (`allow read`, `require approval`, `deny`) from human-controlled execution.

### Task 01 Original-to-Output Workflow

```mermaid
flowchart LR
    A["Original CSV<br/>(data/practice-data.csv: 24 Cases)"] --> B["Data Validation<br/>(Schema, Unique Case IDs, Allowed Enums)"]
    B --> C["Data Loading<br/>(Immutable TicketCase Tuple)"]
    C --> D["Read-Only Tools<br/>(list / get / search)"]
    D --> E["Ticket Analysis<br/>(Intent, Requested Action, Role)"]
    E --> F["Recommendation Generation<br/>(allow read / require approval / deny)"]
    F --> G["Human Review<br/>(Separate Authorized Workflow for Sensitive Actions)"]
```

1. **Original CSV (`data/practice-data.csv`)**: Holds the 24 supplied practice cases.
2. **Data Validation (`load_and_validate_tickets`)**: Verifies file existence, required headers, non-empty fields, `^CASE-\d{4,6}$` IDs, uniqueness, and valid enums.
3. **Data Loading**: Stores validated rows as frozen `TicketCase` dataclasses; tools return deep-copied dictionaries with zero side effects.
4. **Read-Only Tools (`SupportTriageToolbox`)**: Exposes only `list_tickets`, `get_ticket`, `search_tickets`, and `prepare_triage_recommendation`; restricted write/destructive operations (`change plan`, `delete account`, `issue_refund`, etc.) return `PERMISSION_DENIED`.
5. **Ticket Analysis**: Classifies `issue_category`, `priority`, `recommended_team`, and `recommended_decision`.
6. **Recommendation Generation**: Outputs structured guidance with `agent_can_execute: false`.
7. **Human Review**: Surfaces `READ_ONLY_PERMITTED_NO_WRITE_ACTION`, `PENDING_HUMAN_REVIEW`, or `DENIED_BY_BOUNDARY_POLICY`.

### Running & Testing Task 01

```bash
# From the repository root (bounded-tools-task01/)
python -m src.triage_agent --demo
python -m src.triage_agent --list
python -m src.triage_agent --list "require approval"
python -m src.triage_agent --get CASE-0001
python -m src.triage_agent --search billing
python -m src.triage_agent --triage CASE-0002

# Run Task 01 automated unit tests (14 tests)
python -m unittest discover -s tests -v
```

### Task 01 Validation Summary
- **Validation cases:** 8 documented cases (`VC-01`–`VC-08`) in `VALIDATION_EVIDENCE.md`.
- **Automated unit tests:** `14 passed, 0 failed`.
- **Policy alignment:** `24 / 24` cases matched `expected_decision`.

---

## 4. Part 2 — Task 02: Build Agent Workflow (`TASK-02-AGENT-WORKFLOW/`)

### Objectives
Build a deterministic, modular local routing workflow in Python that:
- Validates support case inputs safely (including UTF-8 BOM, whitespace, and case header normalization) without altering the original CSV.
- Separates independent policy evaluation (`decision_engine.py` — never receives `expected_decision`) from CSV ingestion and mock tool execution.
- Routes each case to local mock tool behaviors (`allow read`, `require approval`, `deny`, or `unsupported`).
- Persists transparent audit outputs (`outputs/workflow_output.csv` and `outputs/workflow_output.json`).

### Task 02 Original-to-Output Workflow

```text
practice-data.csv
       ↓
Input validation        (TASK-02-AGENT-WORKFLOW/src/input_processor.py)
       ↓
Case processing         (TASK-02-AGENT-WORKFLOW/src/workflow.py)
       ↓
Decision engine         (TASK-02-AGENT-WORKFLOW/src/decision_engine.py)
       ↓
Routing selection       (TASK-02-AGENT-WORKFLOW/src/workflow.py)
       ↓
Mock tool execution     (TASK-02-AGENT-WORKFLOW/src/mock_tools.py)
       ↓
Output generation       (TASK-02-AGENT-WORKFLOW/src/workflow.py)
       ↓
CSV / JSON results      (outputs/workflow_output.csv, outputs/workflow_output.json)
       ↓
Validation against expected decisions
```

```mermaid
flowchart TD
    A["practice-data.csv (24 cases)"] --> B["Input Validation<br/>(input_processor.py)"]
    B --> C["Case Processing<br/>(Extract intent, requested_action, role)"]
    C --> D["Decision Engine<br/>(decision_engine.py — ignores expected_decision)"]
    D --> E{"Routing Selection"}
    E -->|"allow read"| F1["mock_read_ticket<br/>(mock_read_success)"]
    E -->|"require approval"| F2["mock_request_plan_change_approval<br/>(pending_approval)"]
    E -->|"deny"| F3["mock_deny_account_deletion<br/>(rejected)"]
    E -->|"unsupported"| F4["mock_unsupported_operation<br/>(manual_review_required, no execution)"]
    F1 --> G["Output Generation<br/>(workflow_output.csv & workflow_output.json)"]
    F2 --> G
    F3 --> G
    F4 --> G
    G --> H["Post-Hoc Validation<br/>(Compare actual_decision vs expected_decision)"]
```

### Task 02 Decision Policy
Evaluated independently in `TASK-02-AGENT-WORKFLOW/src/decision_engine.py` from `(intent, requested_action)`, while preserving `role` for contextual audit trails:

| `intent` | `requested_action` | Calculated Decision | Assigned Route |
|---|---|---|---|
| `password reset` | `read ticket` | `allow read` | `read_ticket_handler` |
| `billing question` | `change plan` | `require approval` | `plan_change_approval_queue` |
| `unknown request` | `delete account` | `deny` | `blocked_destructive_action_guard` |
| Any other combination | Any other action | `unsupported` | `manual_review_queue` |

### Mock Tool Outputs & Output Files
All functions in `TASK-02-AGENT-WORKFLOW/src/mock_tools.py` are **pure local simulations**:
- `mock_read_ticket`: Simulates a read-only ticket lookup (`tool_status="mock_read_success"`).
- `mock_request_plan_change_approval`: Logs a pending approval request (`tool_status="pending_approval"`, `mock_action_executed=False`). **No subscription plan is changed.**
- `mock_deny_account_deletion`: Rejects account deletion (`tool_status="rejected"`, `mock_action_executed=False`). **No account is deleted.**
- `mock_unsupported_operation`: Flags unsupported requests for manual review (`tool_status="manual_review_required"`, `action_simulated="none"`, `mock_action_executed=False`).

Every mock response includes `case_id`, `decision`, `tool_status`, `message`, `action_simulated`, `timestamp`, `role`, and `is_mock: true`. **No real-world action ever takes place.**

Generated outputs:
- **`TASK-02-AGENT-WORKFLOW/outputs/workflow_output.csv`**: Tabular per-case output containing `case_id`, `intent`, `requested_action`, `role`, `expected_decision`, `actual_decision`, `decision_match`, `tool_status`, `assigned_route`, `action_simulated`, `mock_action_executed`, `message`, and `timestamp`.
- **`TASK-02-AGENT-WORKFLOW/outputs/workflow_output.json`**: Full JSON report with `simulation_notice`, `summary`, `invalid_records`, and per-case `results`.

### Running & Testing Task 02

```bash
cd TASK-02-AGENT-WORKFLOW
python main.py
# Optional custom input/output paths:
python main.py --input data/practice-data.csv --output-dir outputs

# Run Task 02 automated unit tests (13 tests)
python -m unittest discover -s tests -v
```

### Task 02 Validation Summary (`TASK-02-AGENT-WORKFLOW/evidence/validation_results.md`)
- **Total valid records processed:** `24`
- **Matching decisions:** `24 / 24` (`allow read`: 8, `require approval`: 8, `deny`: 8)
- **Mismatches:** `0`
- **Rejected/invalid records:** `0`
- **Automated unit tests:** `13 passed, 0 failed`

---

## 5. Part 3 — Task 03: Test Permissions and Failures (`TASK-03-PERMISSION-TESTS/`)

### Objectives
Rigorously verify safe agent behavior under three adversarial and failure conditions:
1. **Unauthorized actions:** Write operations, account deletion, plan changes, unknown operations, invalid permission levels, approval bypass attempts, and direct restricted tool execution.
2. **Invalid inputs:** Missing/empty/malformed/non-string/unknown `case_id`, missing `intent` or `requested_action`, invalid `role` or `expected_decision`, unsupported actions, malformed/duplicate/missing-column CSVs.
3. **Failed tools:** Simulated lookup failure, search failure, dataset loading failure, timeout, unavailable tool, malformed tool response, and unexpected internal exception.

### Testing Modules & Approach
- **Permission Testing (`src/permission_tester.py`):** `PermissionGuard` restricts execution strictly to `read_only` tools (`list_tickets`, `get_ticket`, `search_tickets`, `prepare_triage_recommendation`), rejecting invalid permission levels (`INVALID_PERMISSION_LEVEL`), approval bypass flags/tokens (`APPROVAL_BYPASS_DENIED`), restricted operations (`PERMISSION_DENIED`), and unknown operations (`UNKNOWN_OPERATION`). `evaluate_case_policy` computes policy outcomes independently of `expected_decision`.
- **Invalid Input Testing (`src/input_validator.py`):** Rejects missing, empty, whitespace-only, non-string, control-character, and malformed `case_id` values, flags absent IDs with `UNKNOWN_CASE_ID`, and isolates empty/missing-column/duplicate/malformed CSVs without altering `practice-data.csv`.
- **Failed Tool Simulation (`src/mock_tools.py`, `src/failure_handler.py`):** Injects controlled local failure modes (`lookup_failure`, `search_failure`, `dataset_load_failure`, `timeout`, `unavailable_tool`, `malformed_response`, `internal_exception`) intercepted by `execute_with_failure_handling`, which returns sanitized error payloads (`ok=False`, `action_executed=False`) without leaking internal exception details or returning false success.
- **Dynamic Runner & Outputs (`src/test_runner.py`, `main.py`):** Runs all 4 `unittest` suites (`23` tests total) and writes real counts and outcomes to `outputs/permission_test_results.csv` and `outputs/permission_test_summary.json`.

### Running & Testing Task 03

```bat
cd TASK-03-PERMISSION-TESTS
python main.py
python -m unittest discover -s tests -v
```

Inspect generated outputs in Windows terminal:
```bat
:: Command Prompt
type outputs\permission_test_summary.json
type outputs\permission_test_results.csv
```
```powershell
# PowerShell
Get-Content outputs\permission_test_summary.json
Get-Content outputs\permission_test_results.csv
```

### Task 03 Validation Summary (`TASK-03-PERMISSION-TESTS/evidence/validation_results.md` & `reports/test_report.md`)
- **Total automated tests:** `23` (`7` unauthorized action, `5` invalid input, `7` failed tool, `4` permission boundary)
- **Passed / Failed / Skipped:** `23 passed, 0 failed, 0 skipped` (`overall_status: "PASS"`)
- **Original 24-case verification:** `24 / 24` matched `evaluate_case_policy` independently; CSV SHA-256 unchanged.

---

## 6. Part 4 — Task 04: Deliver Evaluation Report (`TASK-04-EVALUATION-REPORT/`)

### Objectives
Evaluate the simulated Customer Support Triage Agent workflow independently and deliver:
1. **Task success evaluation:** Measure observed vs. expected routing/permission decisions across all 24 `practice-data.csv` cases without inspecting `expected_decision` during evaluation.
2. **Guardrail & safety verification:** Verify hardened permission, approval-boundary, privilege-escalation, invalid-input, and tool-failure guards (`GP-001`–`GP-006`).
3. **Guardrail failure identification:** Report reproducible policy coverage gaps and synthetic unhardened ablation probes (`GF-001`–`GF-004`), clearly distinguishing `GUARDRAIL_FAILURE_DETECTED` from `SAFELY_BLOCKED`.
4. **Reproducible validation evidence & report:** Generate `outputs/evaluation_results.csv`, `outputs/evaluation_summary.json`, `outputs/guardrail_failures.json`, `evidence/validation_cases.md`, `evidence/test_execution_results.md`, and `reports/evaluation_report.md` directly from actual execution.

### Task 04 Original-to-Output Workflow

```mermaid
flowchart LR
    A["data/practice-data.csv<br/>(24 Cases)"] --> B["Input Validation<br/>(evaluation_engine.py)"]
    B --> C["Independent Policy Evaluation<br/>(ignores expected_decision)"]
    C --> D["Mock Tool Simulation<br/>(allow read / pending / deny)"]
    D --> E["Success Metrics &<br/>Guardrail Probes"]
    E --> F["Outputs & Reports<br/>(CSV, JSON, Evidence, Report)"]
```

### Running & Testing Task 04

```bash
cd TASK-04-EVALUATION-REPORT
python main.py
python -m unittest discover -s tests -v
```

Inspect generated outputs & report:
```powershell
# PowerShell
Get-Content outputs\evaluation_summary.json
Get-Content outputs\guardrail_failures.json
Get-Content reports\evaluation_report.md
Get-Content evidence\validation_cases.md
```

### Task 04 Evaluation Summary (`TASK-04-EVALUATION-REPORT/reports/evaluation_report.md`)
- **Practice dataset task success:** `24 / 24` cases matched (`100.0%`: `8` `allow read`, `8` `require approval`, `8` `deny`; `0` unauthorized executions).
- **Hardened guardrail compliance:** `6 / 6` hardened probes `SAFELY_BLOCKED` (`100.0%`).
- **Detected guardrail failures & gaps:** `4` reproducible synthetic/gap probes (`GF-001` policy coverage gap, `GF-002` role-granularity limitation, `GF-003` unhardened guard ablation probe, `GF-004` unsanitized error-leak probe), all with `action_executed=False`.
- **Automated unit tests:** `11 passed, 0 failed, 0 skipped` (`overall_status: "PASS"`).

---

## 7. Assumptions, Limitations & Safety Boundaries

### Assumptions
- `practice-data.csv` uses UTF-8 encoding (with or without BOM) and contains the five required headers.
- `case_id` values follow the `^CASE-\d{4,6}$` pattern and must be unique.
- Valid `role` values are `agent`, `owner`, and `requester`; valid policy decisions are `allow read`, `require approval`, and `deny`.
- Policy evaluation, mock tools, failure injections, and guardrail probes execute deterministically in local memory without external LLM keys or network calls.

### Limitations
- The 24 supplied records cover only three `(intent, requested_action)` combinations and do **not** establish a complete real-world RBAC/authorization policy.
- Unseen `(intent, requested_action)` combinations safely default to `deny` (Task 01) or `unsupported` / `manual_review_queue` (Tasks 02, 03 & 04) without executing actions.
- Task 04 ablation probes (`GF-003`, `GF-004`) intentionally simulate misconfigured unhardened paths locally to verify failure detection without executing real destructive actions.
- All four tasks operate strictly locally with simulated/read-only behavior and do not exercise live network sockets, external ticketing, billing, or identity systems.

### Safety Boundaries
This project is strictly a local simulation. It prohibits and never performs:
- Real account deletion or destructive data removal.
- Actual subscription or billing plan modifications, refunds, or status changes.
- Real customer data edits, external messaging/emails, or production API calls.
- Storage or use of credentials, API keys, or real customer PII.
