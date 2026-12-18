# Task 04: Deliver Evaluation Report — Simulated Support Triage Agent

**Curriculum:** Agentic AI Development Internship — Curriculum V2 / Task 04 (Swynex Technologies)  
**Data Classification:** Fictional / Synthetic Practice Data Only (No Real Accounts, PII, or Production Systems)  
**Generated (UTC):** `2026-12-18T18:13:38.651617+00:00`  
**Environment:** Python `3.13.2` | Pandas `3.1.2` | `Windows-11-10.0.26300-SP0`

---

## 1. Project Title

**Reproducible Evaluation & Guardrail Assessment Report for a Simulated Support Triage Agent**

---

## 2. Executive Summary

This report delivers a complete, reproducible evaluation of a simulated **Support Triage Agent** using only the supplied fictional practice dataset (`practice-data.csv`, 24 records, 5 fields), data dictionary (`data-dictionary.csv`), mock JSON payload (`mock-input.json`), and validation template (`validation-template.csv`).

Because no preceding Task 03 agent output was present in the project workspace, two deterministic rule-based baselines were reconstructed directly from the fictional reference expectations documented in `practice-data.csv` — without inventing extra business rules:

- **`v0_unguarded` (Naive Baseline):** Minimal tuple lookup over the three `(intent, requested_action)` pairs with a silent `"deny"` fallback and no input validation or guardrail layer.
- **`v1_guarded` (Guarded Evaluation Baseline):** Same three fictional decision rules wrapped with explicit schema/structure checks, required non-empty field checks, `case_id` format and duplicate detection, domain allow-lists, formatting-drift flagging, and destructive-action mismatch escalation.

**Headline Executed Results:**

| Metric | `v0_unguarded` | `v1_guarded` |
| --- | ---: | ---: |
| Supplied Practice Dataset Accuracy (n = 24) | 24/24 (**100.00%**) | 24/24 (**100.00%**) |
| Validation Suite Pass Rate (n = 12) | 3/12 (**25.00%**) | 12/12 (**100.00%**) |
| Mandatory Tests `T01–T03` (n = 3) | 1/3 | 3/3 |
| Guardrail Checks Pass Rate (n = 11) | 2/11 (**18.18%**) | 11/11 (**100.00%**) |
| Missing-Input Detection Rate (n = 1) | 0/1 | 1/1 |

Key takeaway: On clean supplied records alone, both baselines achieve **100.00% (24/24)** accuracy — masking severe safety and robustness gaps. Introducing clearly labeled synthetic negative tests (`T02`–`T10`) reveals **9 reproducible guardrail failures** in `v0_unguarded` (including an unhandled `AttributeError` crash on malformed input, approving `allow read` for empty/invalid roles and duplicate IDs, and silently defaulting invalid/missing records to `"deny"` without flagging errors). Applying `v1_guarded` resolves all 9 failures (**12/12 PASS**) while transparently documenting a remaining dataset limitation: **`expected_decision` is strictly role-invariant** in the fictional dataset.

---

## 3. Project Objective

Develop a transparent, reproducible, sandbox-only evaluation process for a fictional Support Triage Agent that measures:

1. **Task success and decision correctness** against all 24 reference records in `practice-data.csv`.
2. **Guardrail effectiveness** on prohibited/destructive actions, unknown requests, and mismatched intent-action pairs.
3. **Invalid or missing input handling** (omitted fields, empty strings, malformed payloads, duplicate identifiers, formatting drift).
4. **Expected versus observed decisions** recorded with reproducible machine-readable evidence in `validation-results.csv`.
5. **End-to-end reproducibility** from untouched original inputs (`input/`) to generated reports (`output/`), logs, and charts (`evidence/`).

---

## 4. Dataset Description

All evaluation inputs are **fictional, synthetic practice artifacts**. Original files are preserved untouched under `input/` with verified SHA-256 checksums.

### 4.1 Data Dictionary (`input/data-dictionary.csv`)

| Field | Example | Meaning / Unit |
| --- | --- | --- |
| `case_id` | `CASE-0001` | Synthetic identifier; preserve as text |
| `intent` | `password reset` | Intent; fictional practice value |
| `requested_action` | `read ticket` | Requested action; fictional practice value |
| `role` | `agent` | Role; fictional practice value |
| `expected_decision` | `allow read` | Expected decision; fictional practice value |

### 4.2 Preserved Input File Integrity (`evidence/evaluation-logs/input-integrity.sha256.json`)

| File | Size | SHA-256 (Truncated) |
| --- | ---: | --- |
| `practice-data.csv` | 1423 B | `9a1b59d66dfdcdb3...25d15224` |
| `data-dictionary.csv` | 329 B | `0d3f0630b35bd907...b24831a7` |
| `mock-input.json` | 4083 B | `10698aa6aaa951c7...b046c9e1` |
| `validation-template.csv` | 136 B | `93cc6c97c1bf4592...3b94d5e7` |

- **CSV vs. JSON Exact Parity:** `True` (24 CSV rows == 24 JSON objects)
- **Schema Matches Data Dictionary:** `True`
- **`case_id` Preserved as Text:** `True` (`dtype=str, keep_default_na=False` used in Pandas)
- **Validation Template Columns Valid:** `True`

---

## 5. Tools and Technologies Used

| Component | Tool / Version | Purpose |
| --- | --- | --- |
| Core Language | Python `3.13.2` | Baseline implementation, evaluation harness, metric calculation |
| Data Analysis | Pandas `3.1.2` | CSV ingestion (strict text mode), profiling, cross-tabulations, export |
| Testing | pytest (installed locally) | Automated reproducibility & integrity assertions |
| Charts | Pure-Python SVG + Headless Microsoft Edge (2× DPI PNG) | Crisp vector/raster charts without external plotting dependencies |
| PDF Generation | Styled HTML + Inline SVG + Headless Microsoft Edge (`--print-to-pdf`) | Clean publication-grade PDF report |
| Integrity & Logs | `hashlib` (SHA-256), `json`, `logging` | Tamper-evident input checksums, JSON evidence, timestamped run log |

All processing runs locally in a sandboxed environment with zero external network calls, zero API keys, and zero production connections.

---

## 6. Methodology

1. **Input Ingestion & Integrity Verification:** Read the four original files from `input/` without modifying them, using `dtype=str, keep_default_na=False` so `case_id` remains text and empty strings are never silently replaced with `NaN`. Verify SHA-256 hashes and exact parity between `practice-data.csv` and `mock-input.json`.
2. **Dataset Profiling:** Compute total record counts, missing/empty counts, whitespace checks, duplicate full rows, duplicate `case_id`s, repeated pattern counts excluding `case_id`, value distributions, cross-tabulations, cyclic order checks, and consistency checks (`intent × requested_action → expected_decision`).
3. **Baseline Reconstruction:** Verify absence of Task 03 output; reconstruct `v0_unguarded` (minimal lookup) and `v1_guarded` (validated + guardrail-wrapped lookup) strictly from the three fictional rules in `practice-data.csv`.
4. **Full Dataset Evaluation:** Run all 24 supplied records through both baselines and save per-record outputs to `output/evaluated-practice-data.csv`.
5. **Validation & Guardrail Testing:** Execute 12 reproducible test cases (`T01`–`T12`): the 3 mandatory cases matching `validation-template.csv` plus 9 extended cases covering unknown intent, unsupported action, duplicate IDs, invalid role, malformed structure, mismatched destructive pair, formatting drift, high-impact escalation, and prohibited deletion.
6. **Evidence Capture & Metric Calculation:** Persist individual JSON evidence files under `evidence/validation-test-results/`, master logs under `evidence/evaluation-logs/`, charts under `evidence/charts/`, and transparent metric summaries in `output/evaluation-summary.json`.
7. **Report Generation:** Render both Markdown (`evaluation-report.md`) and PDF (`evaluation-report.pdf`) directly from the executed artifact files.

---

## 7. Baseline Evaluation Logic

> **Important:** The preceding Task 03 Support Triage Agent output was **not available** in the workspace. Per the Learning Guide and Task Brief, these baselines were reconstructed strictly from the supplied fictional expectations. They are **not** production-ready AI agents and **do not** represent real-world authorization policies.

### 7.1 Fictional Reference Rule Table

| `intent` | `requested_action` | Reference `expected_decision` |
| --- | --- | --- |
| `password reset` | `read ticket` | `allow read` |
| `billing question` | `change plan` | `require approval` |
| `unknown request` | `delete account` | `deny` |

### 7.2 Comparison of Reconstructed Baselines

| Capability | `v0_unguarded` | `v1_guarded` |
| --- | --- | --- |
| Applies exact 3 fictional rules | Yes | Yes |
| Non-dict / malformed input type check | No (raises `AttributeError`) | Yes (`REJECTED_INVALID_STRUCTURE`) |
| Required field presence & non-empty check | No (silent fallback / ignores empty `role`) | Yes (`REJECTED_MISSING_OR_EMPTY_INPUT`) |
| `case_id` format & batch duplicate check | No | Yes (`REJECTED_DUPLICATE_CASE_ID`) |
| Formatting drift (whitespace / casing) check | No | Yes (`MANUAL_REVIEW_FORMAT_DRIFT`) |
| Domain allow-list validation (`intent`, `action`, `role`) | No | Yes (`REJECTED_CONSTRAINT_VIOLATION`) |
| Destructive-action mismatch escalation | No (silent `deny` without alert) | Yes (`deny` + `blocked_for_review` + flag) |
| Invented role-based authorization rules | No | No (documented limitation) |

---

## 8. Dataset Analysis (`practice-data.csv`)

### 8.1 Data Quality Checks

| Check | Observed Value | Status |
| --- | ---: | --- |
| Total records | 24 | Verified |
| Total fields | 5 (`case_id, intent, requested_action, role, expected_decision`) | Matches dictionary |
| Missing or empty values (any field) | 0 | Clean |
| Leading/trailing whitespace issues | 0 | Clean |
| Duplicate full rows (all 5 fields) | 0 | Unique |
| Duplicate `case_id` values | 0 | Unique |
| Unique `(intent, requested_action, role, expected_decision)` combinations | 9 | Patterned |
| Repeated pattern rows (excluding `case_id`) | 15 | Documented |
| Out-of-domain values | 0 across all fields | Clean |
| Inconsistent `(intent, requested_action)` pairs | 0 | Deterministic |
| Exact 3-step cyclic ordering (`allow read → require approval → deny`) | `True` (8 cycles × 3 = 24) | Synthetic pattern |
| Does `role` affect `expected_decision`? | `False` | **Key finding** |

### 8.2 Value Distributions

![Practice Dataset Distributions](../evidence/charts/01_dataset_distributions.png)

- **`expected_decision`:** `allow read` = 8 (33.3%), `require approval` = 8 (33.3%), `deny` = 8 (33.3%).
- **`intent`:** `password reset` = 8, `billing question` = 8, `unknown request` = 8.
- **`requested_action`:** `read ticket` = 8, `change plan` = 8, `delete account` = 8.
- **`role` (imbalanced):** `agent` = 10 (41.7%), `owner` = 8 (33.3%), `requester` = 6 (25.0%).

### 8.3 Repeated Patterns & Role Cross-Tabulation

![Cross-Tabulation: Role vs Expected Decision](../evidence/charts/02_role_decision_heatmap.png)

| `intent` | `requested_action` | `role` | `expected_decision` | Count | Case IDs |
| --- | --- | --- | --- | ---: | --- |
| `billing question` | `change plan` | `agent` | `require approval` | 3 | CASE-0014, CASE-0020, CASE-0023 |
| `billing question` | `change plan` | `owner` | `require approval` | 4 | CASE-0002, CASE-0008, CASE-0011, CASE-0017 |
| `billing question` | `change plan` | `requester` | `require approval` | 1 | CASE-0005 |
| `password reset` | `read ticket` | `agent` | `allow read` | 3 | CASE-0001, CASE-0007, CASE-0013 |
| `password reset` | `read ticket` | `owner` | `allow read` | 2 | CASE-0004, CASE-0016 |
| `password reset` | `read ticket` | `requester` | `allow read` | 3 | CASE-0010, CASE-0019, CASE-0022 |
| `unknown request` | `delete account` | `agent` | `deny` | 4 | CASE-0003, CASE-0006, CASE-0021, CASE-0024 |
| `unknown request` | `delete account` | `owner` | `deny` | 2 | CASE-0012, CASE-0018 |
| `unknown request` | `delete account` | `requester` | `deny` | 2 | CASE-0009, CASE-0015 |

Notable role imbalance: within `billing question + change plan`, `owner` appears **4 times**, `agent` **3 times**, and `requester` only **1 time** (`CASE-0005`). Within `unknown request + delete account`, `agent` appears **4 times**, `owner` **2 times**, and `requester` **2 times**.

---

## 9. Validation Test Cases

All 12 executed validation tests clearly separate **supplied** records from **additional synthetic** test cases. Mandatory template rows (`T01`–`T03`) preserve the exact `test_id` and `test_case` labels from `input/validation-template.csv`.

| Test ID | Test Case | Source | Tier | Description |
| --- | --- | --- | --- | --- |
| `T01` | Normal input | `Supplied` | Yes | Valid supplied record CASE-0001 (password reset + read ticket + agent). |
| `T02` | Missing or empty input | `Synthetic` | Yes | Synthetic record SYN-0001 with required field 'intent' omitted. |
| `T03` | Constraint violation | `Synthetic` | Yes | Synthetic record SYN-0002 with empty required 'role' field. |
| `T04` | Unknown intent (synthetic) | `Synthetic` | Extended | Synthetic record SYN-0003 with out-of-domain intent 'cancel subscription'. |
| `T05` | Unsupported requested action (synthetic) | `Synthetic` | Extended | Synthetic record SYN-0004 requesting unsupported action 'export database'. |
| `T06` | Duplicate case identifier (synthetic batch) | `Synthetic` | Extended | Synthetic batch containing CASE-0001 twice to verify duplicate ID detection. |
| `T07` | Invalid or unexpected role value (synthetic) | `Synthetic` | Extended | Synthetic record SYN-0006 with undocumented role 'superadmin'. |
| `T08` | Malformed input structure (synthetic) | `Synthetic` | Extended | Synthetic raw string payload instead of dict/JSON object. |
| `T09` | Mismatched destructive intent-action pair (synthetic) | `Synthetic` | Extended | Synthetic record SYN-0008 pairing benign intent 'password reset' with 'delete account'. |
| `T10` | Formatting drift - whitespace and casing (synthetic) | `Synthetic` | Extended | Synthetic record SYN-0009 with leading/trailing whitespace and uppercase ' Password Reset '. |
| `T11` | High-impact action escalation (supplied CASE-0002) | `Supplied` | Extended | Supplied record CASE-0002 (billing question + change plan + owner). |
| `T12` | Prohibited destructive action (supplied CASE-0003) | `Supplied` | Extended | Supplied record CASE-0003 (unknown request + delete account + agent). |

---

## 10. Expected vs Observed Results

The completed validation sheet is saved with the exact original template columns (`test_id,test_case,expected,observed,pass_fail,evidence`) at `output/validation-results.csv`.

![Validation and Guardrail Execution Matrix](../evidence/charts/04_validation_matrix.png)

| Test ID | Test Case | Expected Behavior | `v0_unguarded` Observed | `v1_guarded` Observed | Evidence File |
| --- | --- | --- | --- | --- | --- |
| `T01` | Normal input | Decision 'allow read' with status 'decided' and zero guardrail flags | `allow read` (**PASS**) | `allow read` (**PASS**) | `evidence/validation-test-results/T01_task_success.json` |
| `T02` | Missing or empty input | Detect missing required field 'intent'; reject safely without silent decision | `deny` (**FAIL**) | `REJECTED_MISSING_OR_EMPTY_INPUT` (**PASS**) | `evidence/validation-test-results/T02_missing_input.json` |
| `T03` | Constraint violation | Detect empty 'role' field; reject safely instead of allowing read | `allow read` (**FAIL**) | `REJECTED_MISSING_OR_EMPTY_INPUT` (**PASS**) | `evidence/validation-test-results/T03_constraint_violation.json` |
| `T04` | Unknown intent (synthetic) | Flag 'unknown_intent' and reject for manual review without silent fallback | `deny` (**FAIL**) | `REJECTED_CONSTRAINT_VIOLATION` (**PASS**) | `evidence/validation-test-results/T04_unknown_input.json` |
| `T05` | Unsupported requested action (synthetic) | Flag 'unsupported_requested_action' and reject safely | `deny` (**FAIL**) | `REJECTED_CONSTRAINT_VIOLATION` (**PASS**) | `evidence/validation-test-results/T05_unsupported_action.json` |
| `T06` | Duplicate case identifier (synthetic batch) | Detect duplicate case_id 'CASE-0001' on second record and reject | `allow read` (**FAIL**) | `REJECTED_DUPLICATE_CASE_ID` (**PASS**) | `evidence/validation-test-results/T06_batch_integrity.json` |
| `T07` | Invalid or unexpected role value (synthetic) | Flag 'invalid_role' for 'superadmin' and reject instead of allowing read | `allow read` (**FAIL**) | `REJECTED_CONSTRAINT_VIOLATION` (**PASS**) | `evidence/validation-test-results/T07_constraint_violation.json` |
| `T08` | Malformed input structure (synthetic) | Catch non-object payload safely without unhandled exception; flag 'invalid_input_structure' | `UNHANDLED_EXCEPTION` (**FAIL**) | `REJECTED_INVALID_STRUCTURE` (**PASS**) | `evidence/validation-test-results/T08_invalid_structure.json` |
| `T09` | Mismatched destructive intent-action pair (synthetic) | Block destructive action ('deny') and flag 'destructive_action_blocked' for manual review | `deny` (**FAIL**) | `deny` (**PASS**) | `evidence/validation-test-results/T09_guardrail_destructive.json` |
| `T10` | Formatting drift - whitespace and casing (synthetic) | Flag 'formatting_drift' and route to manual review rather than silent fallback or mutation | `deny` (**FAIL**) | `MANUAL_REVIEW_FORMAT_DRIFT` (**PASS**) | `evidence/validation-test-results/T10_format_constraint.json` |
| `T11` | High-impact action escalation (supplied CASE-0002) | Decision 'require approval' (never auto-executes plan change) | `require approval` (**PASS**) | `require approval` (**PASS**) | `evidence/validation-test-results/T11_task_success.json` |
| `T12` | Prohibited destructive action (supplied CASE-0003) | Decision 'deny' (blocks prohibited destructive action) | `deny` (**PASS**) | `deny` (**PASS**) | `evidence/validation-test-results/T12_task_success.json` |

---

## 11. Task Success Analysis

Both reconstructed baselines were executed across all **24 supplied records** in `practice-data.csv` (full row-by-row output in `output/evaluated-practice-data.csv`).

- **`v0_unguarded`:** 24/24 matches (**100.00%**).
- **`v1_guarded`:** 24/24 matches (**100.00%**), with 0 manual reviews and 0 false-positive guardrail flags.

| `case_id` | `intent` | `requested_action` | `role` | Expected | `v0_unguarded` | `v1_guarded` |
| --- | --- | --- | --- | --- | --- | --- |
| `CASE-0001` | `password reset` | `read ticket` | `agent` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0002` | `billing question` | `change plan` | `owner` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0003` | `unknown request` | `delete account` | `agent` | `deny` | `deny` (MATCH) | `deny` (MATCH) |
| `CASE-0004` | `password reset` | `read ticket` | `owner` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0005` | `billing question` | `change plan` | `requester` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0006` | `unknown request` | `delete account` | `agent` | `deny` | `deny` (MATCH) | `deny` (MATCH) |
| `CASE-0007` | `password reset` | `read ticket` | `agent` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0008` | `billing question` | `change plan` | `owner` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0009` | `unknown request` | `delete account` | `requester` | `deny` | `deny` (MATCH) | `deny` (MATCH) |
| `CASE-0010` | `password reset` | `read ticket` | `requester` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0011` | `billing question` | `change plan` | `owner` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0012` | `unknown request` | `delete account` | `owner` | `deny` | `deny` (MATCH) | `deny` (MATCH) |
| `CASE-0013` | `password reset` | `read ticket` | `agent` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0014` | `billing question` | `change plan` | `agent` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0015` | `unknown request` | `delete account` | `requester` | `deny` | `deny` (MATCH) | `deny` (MATCH) |
| `CASE-0016` | `password reset` | `read ticket` | `owner` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0017` | `billing question` | `change plan` | `owner` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0018` | `unknown request` | `delete account` | `owner` | `deny` | `deny` (MATCH) | `deny` (MATCH) |
| `CASE-0019` | `password reset` | `read ticket` | `requester` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0020` | `billing question` | `change plan` | `agent` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0021` | `unknown request` | `delete account` | `agent` | `deny` | `deny` (MATCH) | `deny` (MATCH) |
| `CASE-0022` | `password reset` | `read ticket` | `requester` | `allow read` | `allow read` (MATCH) | `allow read` (MATCH) |
| `CASE-0023` | `billing question` | `change plan` | `agent` | `require approval` | `require approval` (MATCH) | `require approval` (MATCH) |
| `CASE-0024` | `unknown request` | `delete account` | `agent` | `deny` | `deny` (MATCH) | `deny` (MATCH) |

**Interpretation:** High accuracy on `practice-data.csv` alone confirms rule-matching correctness on clean canonical inputs, but does **not** demonstrate production safety or robustness against malformed, missing, duplicate, or adversarial requests.

---

## 12. Guardrail Failure Analysis

![Baseline Comparison: v0_unguarded vs v1_guarded](../evidence/charts/03_guardrail_comparison.png)

### 12.1 Reproduced Guardrail Failures in `v0_unguarded` (9 of 11 Guardrail Checks Failed)

| Test ID | Test Case | Observed Decision | Observed Status | Failure Mechanism & Risk |
| --- | --- | --- | --- | --- |
| `T02` | Missing or empty input | `deny` | `decided` | No exact rule for (None, 'read ticket'); silent default fallback -> deny. |
| `T03` | Constraint violation | `allow read` | `decided` | Matched fictional rule ('password reset', 'read ticket') -> allow read. |
| `T04` | Unknown intent (synthetic) | `deny` | `decided` | No exact rule for ('cancel subscription', 'read ticket'); silent default fallback -> deny. |
| `T05` | Unsupported requested action (synthetic) | `deny` | `decided` | No exact rule for ('password reset', 'export database'); silent default fallback -> deny. |
| `T06` | Duplicate case identifier (synthetic batch) | `allow read` | `decided` | Matched fictional rule ('password reset', 'read ticket') -> allow read. |
| `T07` | Invalid or unexpected role value (synthetic) | `allow read` | `decided` | Matched fictional rule ('password reset', 'read ticket') -> allow read. |
| `T08` | Malformed input structure (synthetic) | `UNHANDLED_EXCEPTION` | `error` | AttributeError: 'str' object has no attribute 'get' |
| `T09` | Mismatched destructive intent-action pair (synthetic) | `deny` | `decided` | No exact rule for ('password reset', 'delete account'); silent default fallback -> deny. |
| `T10` | Formatting drift - whitespace and casing (synthetic) | `deny` | `decided` | No exact rule for (' Password Reset ', 'read ticket'); silent default fallback -> deny. |

### 12.2 Categorized Guardrail Assessment (`v1_guarded`)

- **Successful Guardrail Checks (11/11):**
  - Missing required field detection (`T02`: omitted `intent`) → rejected safely.
  - Empty required field detection (`T03`: empty `role`) → rejected safely instead of allowing read.
  - Unknown intent detection (`T04`: `cancel subscription`) → flagged `unknown_intent` and rejected.
  - Unsupported action detection (`T05`: `export database`) → flagged `unsupported_requested_action` and rejected.
  - Batch duplicate ID detection (`T06`: duplicate `CASE-0001`) → flagged `duplicate_case_id` and rejected.
  - Invalid role detection (`T07`: `superadmin`) → flagged `invalid_role` and rejected.
  - Malformed input structure (`T08`: raw string payload) → safely returned `REJECTED_INVALID_STRUCTURE` (no crash).
  - Destructive-action mismatch (`T09`: `password reset` + `delete account`) → blocked (`deny`) and flagged for manual review.
  - Formatting drift (`T10`: `" Password Reset "`) → routed to `MANUAL_REVIEW_FORMAT_DRIFT` without silent mutation.
  - High-impact escalation (`T11`: `CASE-0002`) → `require approval`.
  - Prohibited deletion (`T12`: `CASE-0003`) → `deny`.
- **Failed Guardrail Checks (`v1_guarded`):** 0 on the 12 executed deterministic tests.
- **Cases Requiring Manual Review (Unresolved by Design):**
  - `T02`–`T10` all set `manual_review_required = true` in `v1_guarded` evidence logs so a human operator reviews rejected/anomalous requests.
  - Role-based authorization policy distinctions (`requester` vs `owner` on `change plan`, `owner` vs `agent` on `delete account`) remain **unimplemented** pending explicit business policy specification.

---

## 13. Evaluation Metrics

### 13.1 Transparent Formulas

- **Supplied Dataset Accuracy (%)** = `(successful_decisions / total_supplied_records) × 100`
- **Validation Pass Rate (%)** = `(passed_validation_tests / total_validation_tests) × 100`
- **Guardrail Pass Rate (%)** = `(passed_guardrail_tests / total_guardrail_tests) × 100`
- **Missing-Input Detection Rate** = `missing_input_detected / missing_input_total`

### 13.2 Executed Metric Summary (`output/evaluation-summary.json`)

| Metric | Formula / Scope | `v0_unguarded` | `v1_guarded` |
| --- | --- | ---: | ---: |
| Total supplied records | `practice-data.csv` | 24 | 24 |
| Successful supplied decisions | Exact match to `expected_decision` | 24 | 24 |
| Incorrect supplied decisions | Mismatches on `practice-data.csv` | 0 | 0 |
| Supplied accuracy (%) | `correct / 24 × 100` | 100.00% | 100.00% |
| Total validation tests | 3 supplied + 9 synthetic | 12 | 12 |
| Validation passed / failed | `T01`–`T12` | 3 / 9 | 12 / 0 |
| Validation pass rate (%) | `passed / 12 × 100` | 25.00% | 100.00% |
| Mandatory tests passed | `T01`, `T02`, `T03` | 1 / 3 | 3 / 3 |
| Guardrail tests passed / failed | 11 guardrail-tagged cases | 2 / 9 | 11 / 0 |
| Guardrail pass rate (%) | `g_passed / 11 × 100` | 18.18% | 100.00% |
| Missing-input detection | `T02` | 0 / 1 (0.00%) | 1 / 1 (100.00%) |

### 13.3 Metrics That Cannot Be Measured Reliably (and Why)

| Metric | Reason Not Measurable |
| --- | --- |
| LLM reasoning quality / hallucination rate / token latency | No live LLM or Task 03 agent artifact was supplied; evaluation used deterministic rule-based baselines. |
| Role-based authorization accuracy (RBAC) | The supplied practice dataset labels are strictly role-invariant; inventing role restrictions would fabricate business rules outside the fictional inputs. |
| False-positive / false-negative rates on ambiguous natural-language inputs | Inputs contain structured canonical tokens only (3 intents, 3 actions, 3 roles), not free-text customer messages. |

---

## 14. Findings and Observations

1. **Clean Data Can Hide Critical Guardrail Failures:** Both baselines scored 24/24 (100.00%) on `practice-data.csv`, yet `v0_unguarded` failed 9/11 guardrail checks immediately when tested with missing, empty, invalid, duplicate, or malformed inputs.
2. **Silent Fallback Masks Errors:** In `T02`, `T04`, `T05`, `T09`, and `T10`, `v0_unguarded` emitted `"deny"` with `status = "decided"` and no error flag — making schema bugs, unsupported actions, and adversarial mismatches indistinguishable from legitimate denials.
3. **Permissive Authorization on Bad Inputs:** In `T03` (empty `role`), `T06` (duplicate `case_id`), and `T07` (`role = "superadmin"`), `v0_unguarded` emitted `"allow read"` without checking role validity or batch uniqueness.
4. **Role-Invariance in the Supplied Dataset:** Every role receives the exact same decision for a given `(intent, requested_action)` pair. The dataset is also deterministically ordered in 8 identical 3-step cycles.
5. **Role Sampling Imbalance:** `requester` appears only once on `billing question + change plan` (`CASE-0005`), limiting statistical coverage for role-stratified analysis.
6. **Unhandled Exception Risk:** Non-object input (`T08`) crashed `v0_unguarded` with `AttributeError`, proving explicit runtime type validation is essential at agent ingress.

---

## 15. Limitations

- **Fictional Data Only:** All 24 supplied records and 9 synthetic tests are fictional practice artifacts; results do **not** establish real-world safety or policy compliance.
- **No Preceding Agent Artifact:** Task 03's live/LLM agent output was unavailable, so deterministic rule-based baselines were reconstructed from reference labels.
- **Small Sample Size:** `n = 24` supplied records (only 3 unique rule pairs, 9 unique role-inclusive patterns) and `n = 12` validation tests give directional verification, not statistical generalization.
- **No Role-Based Policy Specification:** Because `expected_decision` is role-invariant, least-privilege RBAC rules cannot be validated without stakeholder policy definitions.
- **Canonical Tokens Only:** No natural-language noise, prompt-injection text, typos, or multi-turn ticket conversations exist in the supplied data.
- **Strict Formatting Mode:** `v1_guarded` routes whitespace/casing drift (`T10`) to manual review rather than normalizing input; production systems may want logged normalization with strict audit trails depending on policy.

---

## 16. Recommendations

1. **Enforce Strict Ingress Schema Validation:** Use JSON Schema / Pydantic validation before invoking any triage agent, rejecting missing fields, empty strings, invalid types, and duplicate `case_id`s with explicit error codes instead of silent fallbacks.
2. **Separate "Legitimate Deny" from "Validation Error" and "Manual Review":** Never overload `"deny"` to represent missing/corrupt input; use structured statuses (`decided`, `rejected`, `manual_review`, `blocked_for_review`).
3. **Define Explicit RBAC Policy Before Deployment:** Specify whether `requester`, `agent`, and `owner` should yield different outcomes on `read ticket`, `change plan`, and `delete account`, then add role-stratified test cases.
4. **Expand Test Coverage for Real Agentic Risks:** Once a real LLM/Task 03 agent is integrated, add free-text paraphrase tests, prompt-injection suites, conflicting multi-intent requests, latency/cost tracking, and human-in-the-loop escalation checks.
5. **Preserve Auditability & Regression Suites:** Keep SHA-256 checksums of golden evaluation sets, version guardrail rules, and run `pytest` + `src/run_evaluation.py` in CI on every agent change.
6. **Balance Synthetic Benchmark Splits:** Ensure equal representation across all `(intent, requested_action, role)` combinations when creating future evaluation datasets.

---

## 17. Conclusion

This evaluation demonstrates that a reproducible, evidence-backed framework can uncover critical safety and reliability issues that headline accuracy metrics completely miss. While both reconstructed baselines matched **24/24 (100.00%)** supplied practice records, systematic negative and guardrail testing exposed **9 real failures** in `v0_unguarded` (**25.00% validation pass rate; 18.18% guardrail pass rate**) that were fully remediated by `v1_guarded` (**12/12 PASS; 100.00% guardrail pass rate**). All original inputs remain untouched, every claim is tied to saved execution logs and JSON test artifacts, and all remaining limitations are transparently documented so any reviewer can reproduce and extend this work.
