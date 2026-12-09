# Bounded Tools — Simulated Support Triage Agent (Task 01)

Implementation of **CURRICULUM V2 / TASK 01: Define Bounded Tools** for the Agentic AI Development Internship.

This project implements a simulated **Support Triage Agent** built directly around the supplied **`practice-data.csv`** dataset (`CASE-0001` through `CASE-0024`). The agent is equipped strictly with **read-only bounded tools**, explicit **input validation**, **machine- and human-readable tool contracts**, and **hard approval boundaries** that prevent autonomous execution of sensitive or destructive operations.

---

## 1. Assignment Objectives

- Define strictly **read-only** agent tools (`list_tickets`, `get_ticket`, `search_tickets`, `prepare_triage_recommendation`).
- Validate and process the supplied `data/practice-data.csv` (`case_id, intent, requested_action, role, expected_decision`).
- Document complete **Tool Contracts** (`TOOL_CONTRACT.md` and `tool_contract.json`).
- Establish **strict approval boundaries** separating AI investigation/recommendation (`allow read`, `require approval`, `deny`) from human-controlled execution.
- Provide reproducible **validation evidence** and automated **unit tests**.

---

## 2. Input Dataset (`data/practice-data.csv`)

The project uses the supplied 24-case `practice-data.csv` dataset with columns:
- `case_id`: `CASE-0001` .. `CASE-0024`
- `intent`: `password reset`, `billing question`, `unknown request`
- `requested_action`: `read ticket`, `change plan`, `delete account`
- `role`: `agent`, `owner`, `requester`
- `expected_decision`: `allow read` (8 cases), `require approval` (8 cases), `deny` (8 cases)

No real customer PII, credentials, or production systems are used or connected.

---

## 3. Technologies Used

- **Python 3.10+** (verified on Python 3.13.5)
- **Python Standard Library only** (`csv`, `dataclasses`, `pathlib`, `re`, `types`, `typing`, `argparse`, `json`, `hashlib`, `unittest`) — zero third-party runtime dependencies required.

---

## 4. Original-to-Output Workflow

```mermaid
flowchart LR
    A["Original CSV<br/>(data/practice-data.csv: 24 Cases)"] --> B["Data Validation<br/>(Schema, Unique Case IDs, Allowed Enums)"]
    B --> C["Data Loading<br/>(Immutable TicketCase Tuple)"]
    C --> D["Read-Only Tools<br/>(list / get / search)"]
    D --> E["Ticket Analysis<br/>(Intent, Requested Action, Role)"]
    E --> F["Recommendation Generation<br/>(allow read / require approval / deny)"]
    F --> G["Human Review<br/>(Separate Authorized Workflow for Sensitive Actions)"]
```

### Stage-by-Stage Breakdown

1. **Original CSV (`data/practice-data.csv`)**: Contains the 24 supplied practice cases (`case_id`, `intent`, `requested_action`, `role`, `expected_decision`).
2. **Data Validation (`load_and_validate_tickets`)**: Verifies file existence, required header columns, non-empty fields, `^CASE-\d{4,6}$` format, uniqueness of `case_id`, and valid enum domains for `intent`, `requested_action`, `role`, and `expected_decision`.
3. **Data Loading**: Stores validated rows as immutable `TicketCase` frozen dataclasses inside a tuple; tools return fresh dictionary copies to guarantee zero in-memory or on-disk side effects.
4. **Read-Only Tools (`SupportTriageToolbox`)**: Exposes only `list_tickets`, `get_ticket`, `search_tickets`, and `prepare_triage_recommendation`. All inputs are validated before querying; restricted write/destructive operations (`change plan`, `delete account`, `issue_refund`, etc.) are excluded and blocked with `PERMISSION_DENIED`.
5. **Ticket Analysis**: Deterministic policy evaluation analyzes `intent`, `requested_action`, and `role` to classify `issue_category`, `priority`, `recommended_team`, and `recommended_decision` (`allow read`, `require approval`, or `deny`).
6. **Recommendation Generation**: Produces a structured recommendation with `agent_can_execute: false` and explicit `human_approval_required` status.
7. **Human Review**: `SimulatedSupportTriageAgent.run_triage_for_ticket` surfaces the final review status (`READ_ONLY_PERMITTED_NO_WRITE_ACTION`, `PENDING_HUMAN_REVIEW`, or `DENIED_BY_BOUNDARY_POLICY`). Any sensitive or destructive action remains outside agent permissions and must be handled in a separate human-controlled workflow.

---

## 5. Project Structure

```text
bounded-tools-task01/
├── data/
│   └── practice-data.csv        # Supplied 24-case internship dataset
├── src/
│   ├── __init__.py              # Package exports for read-only tools
│   ├── support_tools.py         # CSV validation, 4 read-only tools, SupportTriageToolbox
│   └── triage_agent.py          # SimulatedSupportTriageAgent & CLI entrypoint
├── tests/
│   ├── __init__.py              # Test package marker
│   └── test_support_tools.py    # Automated unittest suite (14 tests)
├── README.md                    # Project overview, workflow, setup, limitations
├── TOOL_CONTRACT.md             # Human-readable tool & boundary specifications
├── VALIDATION_EVIDENCE.md       # Executed validation cases and observed evidence
├── tool_contract.json           # Machine-readable tool contract schema
└── requirements.txt             # Standard-library-only dependency note
```

---

## 6. Installation & Execution Instructions

### Prerequisites
- Python 3.10 or later.

### Setup
```bash
cd bounded-tools-task01
# No external pip packages required; requirements.txt confirms standard-library-only usage.
```

### Run the Simulated Support Triage Agent CLI
```bash
# Run full end-to-end demo across allow read, require approval, and deny cases
python -m src.triage_agent --demo

# List all 24 cases or filter by policy status ('allow read', 'require approval', 'deny')
python -m src.triage_agent --list
python -m src.triage_agent --list "require approval"

# Retrieve a specific case
python -m src.triage_agent --get CASE-0001

# Search cases by keyword
python -m src.triage_agent --search billing

# Run full read-only triage workflow for a case
python -m src.triage_agent --triage CASE-0002
```

### Run Automated Unit Tests
```bash
python -m unittest discover -s tests -v
```

---

## 7. Assumptions & Limitations

### Assumptions
- Case identifiers follow `^CASE-\d{4,6}$`.
- In `list_tickets(status=...)`, `status` maps to the case policy decision column (`allow read`, `require approval`, `deny`) since `practice-data.csv` models triage access decisions rather than ticket lifecycle states.
- Triage policy evaluation is deterministic and rule-based for 100% reproducibility without external LLM keys or network calls.

### Limitations
- Evaluated against the 24 structured cases in `practice-data.csv`; arbitrary new intents or requested actions outside the defined policy table safely default to `deny` for human triage.
- By design, the agent has no write-capable tools and cannot execute plan changes, account deletions, refunds, status updates, or external customer messages.
