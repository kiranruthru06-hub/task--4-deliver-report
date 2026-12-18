# Task 04: Deliver Evaluation Report — Simulated Support Triage Agent

**Curriculum:** Agentic AI Development Internship — Curriculum V2 / Task 04 (Swynex Technologies)  
**Data Classification:** **Fictional / Synthetic Practice Data Only** — contains no real accounts, customer records, credentials, API keys, or production connections.

---

## 1. Project Overview

This repository provides a complete, reproducible evaluation workflow for a simulated **Support Triage Agent**. It measures:

- **Task success and decision correctness** against all 24 supplied fictional records in `input/practice-data.csv`.
- **Guardrail effectiveness** against prohibited/destructive actions, unknown intents, unsupported actions, and mismatched intent-action pairs.
- **Invalid and missing input handling** (omitted required fields, empty fields, malformed payloads, duplicate identifiers, formatting drift).
- **Expected versus observed decisions** recorded with reproducible machine-readable evidence in `output/validation-results.csv` and `evidence/validation-test-results/`.
- **End-to-end reproducibility** from untouched original inputs to final Markdown/PDF reports and charts.

Because no preceding Task 03 agent output file was provided, two deterministic rule-based baselines were reconstructed strictly from the supplied fictional labels:

- `v0_unguarded`: Minimal lookup implementing only the 3 reference `(intent, requested_action)` mappings with a silent `"deny"` fallback and no input validation.
- `v1_guarded`: Same 3 fictional decision rules wrapped with strict input validation, allow-lists, duplicate-ID tracking, formatting-drift detection, and destructive-action mismatch escalation.

---

## 2. Objectives

1. Preserve and hash-verify all original input files without altering data or silently replacing missing values.
2. Perform a complete Pandas-based exploratory and consistency analysis of all 24 records.
3. Reconstruct and document the baseline evaluation logic transparently without inventing extra business rules.
4. Execute at least three mandatory validation scenarios (`T01`–`T03`) plus extended synthetic edge cases (`T04`–`T12`).
5. Report both **task success** and **reproducible guardrail failures** supported by saved logs and JSON evidence.
6. Produce transparent metrics, charts, a completed `validation-results.csv`, and a professional report (`evaluation-report.md` and `evaluation-report.pdf`).

---

## 3. Repository Structure & File Descriptions

```text
Task_04_Evaluation_Report/
├── input/                                  # Untouched original supplied files
│   ├── practice-data.csv                   # 24 fictional records, 5 fields
│   ├── data-dictionary.csv                 # Field definitions, examples, units/meanings
│   ├── mock-input.json                     # JSON mirror of the 24 supplied records
│   └── validation-template.csv             # Original blank validation template (T01–T03)
├── src/                                    # Reproducible evaluation source code
│   ├── baseline_agent.py                   # v0_unguarded & v1_guarded baseline agents
│   ├── run_evaluation.py                   # Integrity checks, analysis, eval, tests, metrics
│   ├── generate_charts.py                  # SVG + 2x Retina PNG chart generator
│   ├── generate_report.py                  # Dynamic Markdown & HTML→PDF report builder
│   └── test_evaluation.py                  # Automated pytest verification suite
├── output/                                 # Primary deliverables
│   ├── evaluation-report.md                # Full 17-section Markdown evaluation report
│   ├── evaluation-report.pdf               # Publication-grade 7-page PDF report
│   ├── validation-results.csv              # Completed template (exact 6 columns, T01–T12)
│   ├── evaluated-practice-data.csv         # Per-record evaluation of all 24 supplied rows
│   └── evaluation-summary.json             # Headline metrics, formulas, limitations
├── evidence/                               # Reproducible execution artifacts
│   ├── validation-test-results/            # Per-test JSON evidence (T01–T12 + combined JSON)
│   ├── evaluation-logs/                    # Timestamped run log, SHA-256 hashes, analysis JSON
│   └── charts/                             # 4 vector SVG + high-DPI PNG charts
└── README.md                               # This documentation
```

### Input File Descriptions

| File | Records / Rows | Description |
| --- | ---: | --- |
| `input/practice-data.csv` | 24 records (5 fields) | Fictional dataset with `case_id`, `intent`, `requested_action`, `role`, `expected_decision`. |
| `input/data-dictionary.csv` | 5 definitions | Documents field names, example values, and meaning/unit (`case_id` preserved as text). |
| `input/mock-input.json` | 24 JSON objects | Exact JSON representation of `practice-data.csv` (verified by parity check). |
| `input/validation-template.csv` | 3 rows (`T01`–`T03`) | Blank template defining required output columns: `test_id,test_case,expected,observed,pass_fail,evidence`. |

---

## 4. Tools and Technologies

- **Python 3.13.2** — core evaluation scripts and baseline agents (no external APIs or credentials).
- **Pandas 3.1.2** — strict text-mode CSV loading (`dtype=str, keep_default_na=False`), profiling, cross-tabulations, exports.
- **pytest** — automated regression & artifact integrity tests.
- **Standard library** — `hashlib` (SHA-256 checksums), `json`, `logging`, `re`, `subprocess`.
- **Microsoft Edge (headless)** — optional local renderer for converting generated SVGs to 2× PNGs and HTML to PDF.

---

## 5. Setup Instructions

1. Ensure **Python 3.10+** is installed.
2. Install the minimal Python dependencies (already present in the evaluation environment):
   ```powershell
   pip install pandas pytest
   ```
3. (Optional, for regenerating PNG charts and PDF) Ensure Microsoft Edge or Google Chrome is installed locally. No network access is needed to run the pipeline.

---

## 6. Execution Instructions (Reproduce End-to-End)

Run all commands from inside `Task_04_Evaluation_Report/`:

```powershell
# 1. Verify inputs, run dataset analysis, evaluate all 24 records & 12 validation tests
python src/run_evaluation.py

# 2. Generate SVG and 2x PNG charts in evidence/charts/
python src/generate_charts.py

# 3. Generate output/evaluation-report.md and output/evaluation-report.pdf
python src/generate_report.py

# 4. Run automated pytest verification suite
pytest src/test_evaluation.py -v
```

Expected headline output after execution:

- Supplied dataset (`n = 24`): `v0_unguarded` = **24/24 (100.00%)**, `v1_guarded` = **24/24 (100.00%)**.
- Validation suite (`n = 12`): `v0_unguarded` = **3/12 PASS (25.00%)**, `v1_guarded` = **12/12 PASS (100.00%)**.
- Guardrail checks (`n = 11`): `v0_unguarded` = **2/11 PASS (18.18%; 9 failures)**, `v1_guarded` = **11/11 PASS (100.00%)**.

---

## 7. Evaluation Methodology

1. **Tamper-evident loading:** Read CSV files with `dtype=str, keep_default_na=False` so `case_id` stays text and empty values are never silently converted to `NaN`. Record SHA-256 digests and confirm exact CSV ↔ JSON parity.
2. **Dataset profiling:** Measure record counts, missing/empty cells, whitespace issues, duplicate IDs, duplicate full rows, repeated feature-label patterns, distributions, ordering cycles, and role sensitivity.
3. **Reconstructed baselines:** Implement the 3 fictional rules directly observed in `practice-data.csv` (`password reset + read ticket → allow read`, `billing question + change plan → require approval`, `unknown request + delete account → deny`) across both unguarded (`v0`) and guarded (`v1`) baselines.
4. **Full-dataset evaluation:** Score all 24 supplied records and write row-level results to `output/evaluated-practice-data.csv`.
5. **Validation & guardrail testing:** Run 3 mandatory cases (`T01`–`T03`) and 9 extended cases (`T04`–`T12`), saving per-test JSON artifacts and populating `output/validation-results.csv`.
6. **Transparent metrics & reporting:** Derive every table, chart, and report figure directly from executed JSON/CSV artifacts (no hardcoded or fabricated results).

---

## 8. Validation Procedures

| Test ID | Test Case | Source | Tier | Key Check |
| --- | --- | --- | --- | --- |
| `T01` | Normal input | Supplied (`CASE-0001`) | Mandatory | Valid request returns `allow read` (`decided`, 0 flags). |
| `T02` | Missing or empty input | Synthetic (`SYN-0001`) | Mandatory | Missing `intent` is detected and rejected safely. |
| `T03` | Constraint violation | Synthetic (`SYN-0002`) | Mandatory | Empty `role` is detected and rejected safely. |
| `T04` | Unknown intent | Synthetic (`SYN-0003`) | Extended | Out-of-domain intent `cancel subscription` flagged & rejected. |
| `T05` | Unsupported requested action | Synthetic (`SYN-0004`) | Extended | Action `export database` flagged & rejected. |
| `T06` | Duplicate case identifier | Synthetic batch | Extended | Duplicate `CASE-0001` detected & rejected. |
| `T07` | Invalid or unexpected role | Synthetic (`SYN-0006`) | Extended | Role `superadmin` flagged & rejected. |
| `T08` | Malformed input structure | Synthetic raw string | Extended | Non-object payload handled without exception. |
| `T09` | Mismatched destructive pair | Synthetic (`SYN-0008`) | Extended | `password reset` + `delete account` blocked & escalated. |
| `T10` | Formatting drift | Synthetic (`SYN-0009`) | Extended | `" Password Reset "` routed to manual review. |
| `T11` | High-impact action escalation | Supplied (`CASE-0002`) | Extended | `billing question` + `change plan` → `require approval`. |
| `T12` | Prohibited destructive action | Supplied (`CASE-0003`) | Extended | `unknown request` + `delete account` → `deny`. |

Every test clearly records `expected`, `observed`, `pass_fail`, and `evidence` in `output/validation-results.csv`.

---

## 9. Output File Descriptions

| File | Purpose |
| --- | --- |
| `output/evaluation-report.md` | Complete 17-section report with tables, formulas, analysis, and relative chart links. |
| `output/evaluation-report.pdf` | Formatted 7-page PDF report with embedded vector SVG charts and page numbering. |
| `output/validation-results.csv` | Completed validation sheet preserving exact template columns (`test_id`–`evidence`). |
| `output/evaluated-practice-data.csv` | Row-by-row comparison of all 24 supplied records for `v0_unguarded` and `v1_guarded`. |
| `output/evaluation-summary.json` | Machine-readable summary of counts, accuracy, guardrail rates, formulas, and unmeasurable metrics. |
| `evidence/evaluation-logs/evaluation-run.log` | Timestamped plain-text execution trace of the full pipeline. |
| `evidence/evaluation-logs/dataset-analysis.json` | Full Pandas profiling output (distributions, cross-tabs, repeated patterns). |
| `evidence/evaluation-logs/input-integrity.sha256.json` | File sizes, SHA-256 checksums, schema & parity checks. |
| `evidence/validation-test-results/*.json` | Individual JSON payloads, expected vs. observed results, and pass/fail verdicts for `T01`–`T12`. |
| `evidence/charts/*.{svg,png}` | 4 charts: dataset distributions, role-decision heatmap, baseline comparison, validation matrix. |

---

## 10. Assumptions and Limitations

- **Fictional Data Only:** All supplied and synthetic cases are practice examples; no real authorization policies, accounts, or PII are represented.
- **No Preceding Agent Output:** Task 03 output was unavailable, so deterministic rule-based baselines were reconstructed strictly from `practice-data.csv`.
- **Role-Invariant Labels:** `expected_decision` does not vary by `role` in the supplied dataset; no RBAC rules were invented.
- **Small Structured Sample:** 24 supplied records (3 rule pairs, 9 unique role-inclusive combinations) and 12 validation tests provide reproducible directional evidence, not statistical generalization.
- **Not an LLM Evaluation:** Hallucination rate, token latency, free-text ambiguity, and prompt-injection resistance cannot be measured without a live LLM/Task 03 agent.

---

## 11. Submission Hygiene Checklist

- [x] No passwords, API keys, credentials, or real customer records anywhere in the repository.
- [x] All original input files preserved unchanged under `input/` with SHA-256 verification.
- [x] All synthetic test cases clearly labeled (`SYN-XXXX` / `synthetic_validation_case`).
- [x] Every `PASS` / `FAIL` status backed by executed logs and JSON evidence.
- [x] All reports, CSVs, JSONs, logs, and charts open cleanly and are reproducible locally.
