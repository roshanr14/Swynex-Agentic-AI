# Task 02 — Local Support Triage Agent Routing Workflow

## 1. Project Title
**Swynex Agentic AI Development Internship — Task 02: Build Agent Workflow**

---

## 2. Project Overview
This project implements a deterministic, local **Customer Support Triage Agent Routing Workflow** with simulated (mock) tool outputs. Using the supplied 24-case `practice-data.csv` dataset, the pipeline validates incoming support cases, independently computes routing and permission decisions via a separated policy engine, invokes safe local mock tools, writes structured CSV and JSON outputs, and validates actual decisions against expected dataset outcomes.

---

## 3. Objective
Build a reproducible, zero-dependency local routing workflow in Python that:
- Validates support case inputs safely without altering the original CSV.
- Separates policy evaluation from CSV ingestion and mock tool execution.
- Routes each case to the appropriate mock tool behavior (`allow read`, `require approval`, `deny`, or `unsupported`).
- Persists transparent audit outputs (`workflow_output.csv` and `workflow_output.json`) and automated validation evidence.

---

## 4. Workflow Explanation (Original-to-Output Flow)

```text
practice-data.csv
       ↓
Input validation        (src/input_processor.py)
       ↓
Case processing         (src/workflow.py)
       ↓
Decision engine         (src/decision_engine.py)
       ↓
Routing selection       (src/workflow.py)
       ↓
Mock tool execution     (src/mock_tools.py)
       ↓
Output generation       (src/workflow.py)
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

---

## 5. Architecture

```text
TASK-02-AGENT-WORKFLOW/
├── data/
│   └── practice-data.csv           # Original 24-case dataset (preserved unchanged)
├── src/
│   ├── __init__.py                 # Package exports
│   ├── input_processor.py          # Stage A: CSV reading & row/schema validation
│   ├── decision_engine.py          # Stage B: Independent deterministic policy rules
│   ├── mock_tools.py               # Stage D: Local mock tool functions (no real actions)
│   └── workflow.py                 # Stage C & E: 8-step orchestrator & CSV/JSON writers
├── outputs/
│   ├── workflow_output.csv         # Tabular workflow & validation output
│   └── workflow_output.json        # Structured JSON output with summary & audit fields
├── tests/
│   ├── __init__.py                 # Test package marker
│   └── test_workflow.py            # 12 automated unittest cases
├── evidence/
│   └── validation_results.md       # Executed validation cases & test evidence
├── main.py                         # CLI entrypoint
├── requirements.txt                # Python standard-library-only note
└── README.md                       # Project documentation
```

---

## 6. Input Dataset Description
`data/practice-data.csv` contains **24 records** (`CASE-0001` through `CASE-0024`) with five columns:
- `case_id`: Unique case identifier (`CASE-XXXX`).
- `intent`: `password reset`, `billing question`, or `unknown request`.
- `requested_action`: `read ticket`, `change plan`, or `delete account`.
- `role`: `agent`, `owner`, or `requester`.
- `expected_decision`: Reference ground truth (`allow read`, `require approval`, or `deny`).

**Important:** `expected_decision` is never passed to the decision engine; it is used strictly after routing for validation comparison. `role` is preserved across outputs and audit trails, and per the supplied dataset, each action maps to the same decision regardless of role.

---

## 7. Decision Policy
Evaluated independently in `src/decision_engine.py` from `(intent, requested_action)`:

| `intent` | `requested_action` | Calculated Decision | Assigned Route |
|---|---|---|---|
| `password reset` | `read ticket` | `allow read` | `read_ticket_handler` |
| `billing question` | `change plan` | `require approval` | `plan_change_approval_queue` |
| `unknown request` | `delete account` | `deny` | `blocked_destructive_action_guard` |
| Any other combination | Any other action | `unsupported` | `manual_review_queue` |

---

## 8. Mock Tool Explanation
All tools in `src/mock_tools.py` are **pure local simulations**:
- `mock_read_ticket`: Simulates a read-only ticket lookup (`tool_status="mock_read_success"`).
- `mock_request_plan_change_approval`: Logs a pending approval request (`tool_status="pending_approval"`, `mock_action_executed=False`). **No subscription plan is changed.**
- `mock_deny_account_deletion`: Rejects account deletion (`tool_status="rejected"`, `mock_action_executed=False`). **No account is deleted.**
- `mock_unsupported_operation`: Flags unsupported requests for manual review (`tool_status="manual_review_required"`, `action_simulated="none"`, `mock_action_executed=False`).

Every mock response explicitly includes `case_id`, `decision`, `tool_status`, `message`, `action_simulated`, `timestamp`, `role`, and `is_mock: true`. **No real-world action ever takes place.**

---

## 9. Output File Explanation
Running `main.py` generates:
- **`outputs/workflow_output.csv`**: One row per valid case containing `case_id`, `intent`, `requested_action`, `role`, `expected_decision`, `actual_decision`, `decision_match`, `tool_status`, `assigned_route`, `action_simulated`, `mock_action_executed`, `message`, and `timestamp`.
- **`outputs/workflow_output.json`**: Contains a top-level `simulation_notice`, `summary` counts, `invalid_records` diagnostics, and full per-case `results` (including `policy_reason` and `is_mock`).

---

## 10. Installation / Setup
- **Requirements:** Python 3.10 or later (verified on Python 3.15).
- **Dependencies:** Standard library only (`requirements.txt` requires no `pip install`).

```bash
cd TASK-02-AGENT-WORKFLOW
```

---

## 11. Execution Instructions
```bash
python main.py
```
Optional custom input/output flags:
```bash
python main.py --input data/practice-data.csv --output-dir outputs
```

---

## 12. Testing Instructions
```bash
python -m unittest discover -s tests -v
```

---

## 13. Validation Summary
- **Total valid records processed:** `24`
- **Matching decisions:** `24 / 24` (`allow read`: 8, `require approval`: 8, `deny`: 8)
- **Mismatches:** `0`
- **Rejected/invalid records:** `0`
- **Automated unit tests:** `13 passed, 0 failed` (see `evidence/validation_results.md`).

---

## 14. Assumptions
- `practice-data.csv` uses UTF-8 encoding with the five required headers.
- `case_id` values follow the `CASE-XXXX` pattern and must be unique.
- Valid `role` values are `agent`, `owner`, and `requester`.
- Decisions depend deterministically on `(intent, requested_action)` as observed in the supplied dataset.

---

## 15. Limitations
- The 24 supplied records cover only three `(intent, requested_action)` combinations and do **not** establish a complete real-world RBAC/authorization policy.
- Unseen combinations safely return `unsupported` / manual review rather than guessing permissions.
- Mock tools generate local audit records only and do not integrate with external ticketing, billing, or identity systems.

---

## 16. Safety Boundaries
This project is strictly a local simulation. It prohibits and never performs:
- Real account deletion or destructive data removal.
- Actual subscription or billing plan modifications.
- Real customer data edits, external account access, or production API calls.
- Storage or use of credentials, API keys, or real customer PII.
