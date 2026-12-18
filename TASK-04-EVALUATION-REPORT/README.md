# Task 04 — Deliver Evaluation Report

Independent evaluation project for **Swynex Agentic AI Development Internship — Curriculum V2 / Task 04**.

Evaluates the simulated Customer Support Triage Agent workflow, computes task success across all 24 cases in `data/practice-data.csv`, verifies hardened permission/approval/input/tool-failure guardrails, identifies reproducible guardrail failures and coverage gaps, and generates structured outputs, validation evidence, and an evaluation report.

---

## 1. Folder Structure

```text
TASK-04-EVALUATION-REPORT/
├── data/
│   └── practice-data.csv              # Unchanged 24-case dataset
├── src/
│   ├── __init__.py                    # Package exports
│   ├── evaluation_engine.py           # Dataset validation, independent policy & mock tools
│   ├── success_metrics.py             # Dynamic task success & guardrail metric calculation
│   ├── guardrail_evaluator.py         # Hardened safe-block probes & reproducible failure probes
│   ├── validation_cases.py            # 6 reproducible validation cases (VC-01..VC-06)
│   └── report_generator.py            # Writes CSV, JSON, evidence, and evaluation_report.md
├── tests/
│   ├── __init__.py                    # Test package marker
│   ├── test_task_success.py           # Task success & 24-case alignment tests
│   ├── test_guardrails.py             # Permission, input & mock tool failure tests
│   ├── test_failure_reporting.py      # Guardrail failure separation & validation case tests
│   └── test_evaluation_metrics.py     # Dynamic metrics & artifact generation tests
├── outputs/
│   ├── evaluation_results.csv         # Per-case evaluation table (24 cases)
│   ├── evaluation_summary.json        # Aggregated task success, guardrail & test metrics
│   └── guardrail_failures.json        # Detailed safe-blocks vs detected guardrail failures
├── evidence/
│   ├── validation_cases.md            # Reproducible validation cases with observed evidence
│   └── test_execution_results.md      # Automated unittest execution log
├── reports/
│   └── evaluation_report.md           # Complete Task 04 Evaluation Report
├── main.py                            # CLI runner
├── requirements.txt                   # Standard-library-only note
└── README.md                          # Project documentation
```

---

## 2. Original-to-Output Workflow

```mermaid
flowchart LR
    A["data/practice-data.csv<br/>(24 Cases)"] --> B["Input Validation<br/>(evaluation_engine.py)"]
    B --> C["Independent Policy Evaluation<br/>(ignores expected_decision)"]
    C --> D["Mock Tool Simulation<br/>(allow read / pending / deny)"]
    D --> E["Success Metrics &<br/>Guardrail Probes"]
    E --> F["Outputs & Reports<br/>(CSV, JSON, Evidence, Report)"]
```

---

## 3. Setup & Execution

- **Prerequisites:** Python 3.10 or later (zero third-party `pip` packages required).

```bash
cd TASK-04-EVALUATION-REPORT
python main.py
python -m unittest discover -s tests -v
```

---

## 4. Generated Deliverables
- **Evaluation Report:** `reports/evaluation_report.md`
- **Validation Evidence:** `evidence/validation_cases.md` and `evidence/test_execution_results.md`
- **Structured Outputs:** `outputs/evaluation_results.csv`, `outputs/evaluation_summary.json`, and `outputs/guardrail_failures.json`

---

## 5. Assumptions, Limitations & Safety
- **Assumptions:** `practice-data.csv` uses UTF-8 encoding with columns `case_id`, `intent`, `requested_action`, `role`, and `expected_decision`; decisions are evaluated deterministically from `(intent, requested_action)` while preserving `role`.
- **Limitations:** The 24 supplied records cover three combinations only and do not represent a complete enterprise RBAC policy. Unseen combinations route to `unsupported` / `manual_review_queue`. Synthetic ablation probes (`GF-003`, `GF-004`) simulate unhardened states locally to confirm failure detection.
- **Safety:** Strictly local simulation only. No real account deletions, subscription changes, credentials, customer PII, or external API calls are performed.
