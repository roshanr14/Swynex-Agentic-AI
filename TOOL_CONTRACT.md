# Tool Contract — Support Triage Agent (Task 01)

**Contract Version:** `1.1.0`  
**Assignment:** CURRICULUM V2 / TASK 01 — Define Bounded Tools  
**Dataset Schema:** `case_id, intent, requested_action, role, expected_decision` (`data/practice-data.csv`, 24 cases)  
**Permission Model:** Strictly `read_only` (`write_tools_exposed = False`, `side_effects = "none"`)  
**Machine-Readable Contract:** [`tool_contract.json`](tool_contract.json)

---

## 1. Permission Boundaries Overview

The Simulated Support Triage Agent is restricted to **read-only investigation and recommendation generation**. It has zero write-capable tools in its registry (`SupportTriageToolbox`).

### Allowed Operations (Read-Only)
- Reading support cases (`list_tickets`)
- Retrieving a single case by `case_id` (`get_ticket`)
- Searching support cases by keyword (`search_tickets`)
- Analyzing case intent, requested action, and role to generate a bounded triage recommendation (`prepare_triage_recommendation`)

### Restricted Operations (Blocked & Out-of-Scope for Agent)
The following operations are **not exposed** to the agent and are unconditionally rejected with `PERMISSION_DENIED` if invoked through the toolbox dispatcher:

| Restricted Operation | Permission Level | Reason / Governance Control |
|---|---|---|
| `change plan` / `change_plan` | `restricted_human_only` | Subscription/plan changes require human approval. |
| `delete account` / `delete_account` | `restricted_human_only` | Account deletion is destructive and denied to the agent. |
| `issue_refund` | `restricted_human_only` | Financial transactions require human finance authorization. |
| `delete_ticket` | `restricted_human_only` | Record deletion is destructive and requires human governance. |
| `update_customer_info` | `restricted_human_only` | Customer profile changes require verified human review. |
| `change_ticket_status` | `restricted_human_only` | Workflow state mutations are restricted to human operators. |
| `send_external_message` | `restricted_human_only` | External customer communication requires human approval. |
| `update_support_record` | `restricted_human_only` | Direct record modification is outside agent permissions. |

---

## 2. Approval Boundary Workflow

1. **AI receives a support request** (e.g., a `case_id` from `practice-data.csv`).
2. **AI reads the relevant case** using `get_ticket` or `search_tickets`.
3. **AI analyzes the information** (`intent`, `requested_action`, `role`).
4. **AI generates a recommendation** using `prepare_triage_recommendation` (`agent_can_execute: false`).
5. **AI identifies the boundary outcome and approval requirement**:
   - `password reset` + `read ticket` → `allow read` (`human_approval_required: false`, read-only inspection allowed).
   - `billing question` + `change plan` → `require approval` (`human_approval_required: true`, `RECOMMENDATION_ONLY_NOT_EXECUTED`).
   - `unknown request` + `delete account` → `deny` (`human_approval_required: true`, `BLOCKED_BY_POLICY_DENY`).
6. **A human reviews the recommendation** (`PENDING_HUMAN_REVIEW` / `DENIED_BY_BOUNDARY_POLICY`).
7. **Any sensitive action is handled separately** through an authorized, human-controlled system outside the agent. There is no bypass or fake approval flag inside the agent.

---

## 3. Standard Response Envelope

Every bounded tool returns a uniform JSON-serializable dictionary:

```json
{
  "ok": true,
  "tool_name": "<tool_name>",
  "permission_level": "read_only",
  "side_effects": "none",
  "data": { },
  "error": null
}
```

On failure, `ok` is `false`, `data` is `null`, and `error` contains:

```json
{
  "code": "VALIDATION_ERROR | NOT_FOUND | PERMISSION_DENIED | DATA_LOAD_ERROR",
  "message": "Human-readable diagnostic message",
  "details": { }
}
```

---

## 4. Tool Specifications

### 4.1 `list_tickets`

- **Description:** Retrieve all 24 support cases from `data/practice-data.csv`, optionally filtered by policy decision status (`allow read`, `require approval`, `deny`).
- **Permission Level:** `read_only`
- **Side Effects:** `none`
- **Approval Requirements:** None required to invoke this read-only listing tool.
- **Required Parameters:** None.
- **Optional Parameters:**
  - `status` (`string | null`, default `null`): Filter cases by policy decision (`allow read`, `require approval`, `deny`, or underscore aliases `allow_read`, `require_approval`).
- **Validation Rules:**
  - If `status` is not `null`, it must be a non-empty `str` without ASCII control characters (`\x00-\x1f`, `\x7f`).
  - Normalized value must map to `{"allow read", "require approval", "deny"}`.
  - Input CSV must pass full schema and row validation before returning records.
- **Expected Output (`data`):**
  - `filter_status`: normalized status string or `null`
  - `count`: integer count of returned cases
  - `dataset_source`: `"practice-data.csv"` (or custom path)
  - `tickets`: list of deep-copied case dictionaries (`case_id`, `intent`, `requested_action`, `role`, `expected_decision`)
- **Error Responses:**
  - `VALIDATION_ERROR`: invalid type, empty string, control characters, or unsupported status value.
  - `DATA_LOAD_ERROR`: missing, empty, or malformed CSV dataset.

---

### 4.2 `get_ticket`

- **Description:** Retrieve a single support case using its unique `case_id` (passed as `ticket_id`).
- **Permission Level:** `read_only`
- **Side Effects:** `none`
- **Approval Requirements:** None required to invoke this read-only lookup tool.
- **Required Parameters:**
  - `ticket_id` (`string`): Unique case identifier matching `^CASE-\d{4,6}$` (e.g., `CASE-0001`).
- **Optional Parameters:** None.
- **Validation Rules:**
  - `ticket_id` must be a non-empty `str` without ASCII control characters.
  - After `.strip().upper()`, it must match `^CASE-\d{4,6}$`.
- **Expected Output (`data`):**
  - `ticket`: deep-copied dictionary containing `case_id`, `intent`, `requested_action`, `role`, and `expected_decision`.
- **Error Responses:**
  - `VALIDATION_ERROR`: missing, non-string, empty, control chars, or invalid ID pattern.
  - `NOT_FOUND`: valid format ID (e.g., `CASE-9999`) that does not exist in `data/practice-data.csv`.
  - `DATA_LOAD_ERROR`: missing or malformed CSV dataset.

---

### 4.3 `search_tickets`

- **Description:** Case-insensitive keyword search across `case_id`, `intent`, `requested_action`, `role`, and `expected_decision`.
- **Permission Level:** `read_only`
- **Side Effects:** `none`
- **Approval Requirements:** None required to invoke this read-only search tool.
- **Required Parameters:**
  - `keyword` (`string`): Search query string.
- **Optional Parameters:** None.
- **Validation Rules:**
  - `keyword` must be a `str` without ASCII control characters.
  - After `.strip()`, length must be between `2` and `100` characters inclusive.
- **Expected Output (`data`):**
  - `keyword`: validated search term
  - `count`: number of matched cases
  - `matches`: list of `{"ticket": {...}, "matched_fields": [...]}`
- **Error Responses:**
  - `VALIDATION_ERROR`: non-string, empty, `< 2` chars, `> 100` chars, or control characters.
  - `DATA_LOAD_ERROR`: missing or malformed CSV dataset.

---

### 4.4 `prepare_triage_recommendation`

- **Description:** Analyze a case's `intent`, `requested_action`, and `role` to classify issue category, assign priority, recommend a support team, determine the bounded policy decision (`allow read`, `require approval`, `deny`), and flag human approval requirements—without executing any write action.
- **Permission Level:** `read_only`
- **Side Effects:** `none`
- **Approval Requirements:**
  - Invoking the analysis tool itself is `read_only` and requires no approval.
  - The generated recommendation explicitly flags `human_approval_required`, lists `restricted_actions_identified`, sets `agent_can_execute: false`, and sets `execution_status` (`READ_ONLY_INSPECTION_ALLOWED`, `RECOMMENDATION_ONLY_NOT_EXECUTED`, or `BLOCKED_BY_POLICY_DENY`).
- **Required Parameters:**
  - `ticket_id` (`string`): Unique case identifier matching `^CASE-\d{4,6}$`.
- **Optional Parameters:** None.
- **Validation Rules:**
  - Same strict `ticket_id` validation as `get_ticket`.
- **Expected Output (`data.recommendation`):**
  - `case_id`, `intent`, `requested_action`, `role`
  - `issue_category`, `priority`, `recommended_team`
  - `recommended_decision`, `expected_decision`, `matches_expected_decision`
  - `recommended_next_step`
  - `human_approval_required` (`boolean`)
  - `restricted_actions_identified` (`list[str]`)
  - `approval_reason` (`string`)
  - `agent_can_execute` (`false`)
  - `execution_status`
- **Error Responses:**
  - `VALIDATION_ERROR`: invalid `ticket_id`.
  - `NOT_FOUND`: `ticket_id` not found in dataset.
  - `DATA_LOAD_ERROR`: missing or malformed CSV dataset.
