# Swynex Agentic AI Internship — Support Triage Agent (Task 01 & Task 02)

Unified documentation for **CURRICULUM V2 / TASK 01 (Define Bounded Tools)** and **CURRICULUM V2 / TASK 02 (Build Agent Workflow)**.

This repository implements a simulated **Customer Support Triage Agent** built around the supplied 24-case `practice-data.csv` dataset (`CASE-0001` through `CASE-0024`), progressing from **strictly read-only bounded tool contracts** (Task 01) to a **complete local routing workflow with deterministic policy decisions and mock tool outputs** (Task 02).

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
└── README.md                              # Unified documentation for Task 01 & Task 02
```

---

## 2. Shared Dataset & Technologies

### Input Dataset (`practice-data.csv`)
Both Task 01 and Task 02 use the supplied 24-record `practice-data.csv` dataset (`CASE-0001` through `CASE-0024`) with five columns:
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

## 5. Assumptions, Limitations & Safety Boundaries

### Assumptions
- `practice-data.csv` uses UTF-8 encoding (with or without BOM) and contains the five required headers.
- `case_id` values follow the `CASE-XXXX` pattern and must be unique.
- Valid `role` values are `agent`, `owner`, and `requester`.
- Policy evaluation is deterministic and rule-based for 100% reproducibility without external LLM keys or network calls.

### Limitations
- The 24 supplied records cover only three `(intent, requested_action)` combinations and do **not** establish a complete real-world RBAC/authorization policy.
- Unseen `(intent, requested_action)` combinations safely default to `deny` (Task 01) or `unsupported` / manual review (Task 02) without executing actions.
- Both tasks operate strictly locally with simulated/read-only behavior and do not connect to external ticketing, billing, or identity systems.

### Safety Boundaries
This project is strictly a local simulation. It prohibits and never performs:
- Real account deletion or destructive data removal.
- Actual subscription or billing plan modifications, refunds, or status changes.
- Real customer data edits, external messaging/emails, or production API calls.
- Storage or use of credentials, API keys, or real customer PII.
