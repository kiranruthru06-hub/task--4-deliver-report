"""Reproducible evaluation pipeline for Task 04: Deliver Evaluation Report.

Executes:
  1. Input integrity checks (SHA-256 hashes & CSV vs JSON parity).
  2. Full Pandas dataset analysis on all 24 supplied records.
  3. Baseline evaluation of all 24 records (v0_unguarded vs v1_guarded).
  4. 12 reproducible validation & guardrail tests (3 mandatory + 9 extended).
  5. Transparent metric calculation and JSON/CSV/log artifact generation.

Usage:
  python src/run_evaluation.py
"""

from __future__ import annotations

import hashlib
import json
import logging
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from baseline_agent import (
    ALL_DATASET_FIELDS,
    ALLOWED_ACTIONS,
    ALLOWED_DECISIONS,
    ALLOWED_INTENTS,
    ALLOWED_ROLES,
    FICTIONAL_RULE_MAP,
    evaluate_v0_unguarded,
    evaluate_v1_guarded,
)

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
EVIDENCE_DIR = BASE_DIR / "evidence"
TEST_RESULTS_DIR = EVIDENCE_DIR / "validation-test-results"
LOGS_DIR = EVIDENCE_DIR / "evaluation-logs"

VALIDATION_TEMPLATE_COLUMNS = [
    "test_id",
    "test_case",
    "expected",
    "observed",
    "pass_fail",
    "evidence",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def configure_logger(log_path: Path) -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("task04_eval")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def verify_inputs(logger: logging.Logger) -> tuple[pd.DataFrame, pd.DataFrame, list[dict[str, Any]], pd.DataFrame, dict[str, Any]]:
    practice_path = INPUT_DIR / "practice-data.csv"
    dict_path = INPUT_DIR / "data-dictionary.csv"
    mock_path = INPUT_DIR / "mock-input.json"
    template_path = INPUT_DIR / "validation-template.csv"

    hashes = {
        p.name: {
            "path": str(p.relative_to(BASE_DIR)).replace("\\", "/"),
            "size_bytes": p.stat().st_size,
            "sha256": sha256_file(p),
        }
        for p in [practice_path, dict_path, mock_path, template_path]
    }

    # Read preserving exact strings and empty values (do NOT silently coerce NaN)
    df_practice = pd.read_csv(practice_path, dtype=str, keep_default_na=False)
    df_dict = pd.read_csv(dict_path, dtype=str, keep_default_na=False)
    with mock_path.open("r", encoding="utf-8") as f:
        mock_data = json.load(f)
    df_template = pd.read_csv(template_path, dtype=str, keep_default_na=False)

    # Check schema matches data dictionary
    dict_fields = df_dict["field"].tolist()
    schema_matches_dict = list(df_practice.columns) == dict_fields == list(ALL_DATASET_FIELDS)
    template_matches_cols = list(df_template.columns) == VALIDATION_TEMPLATE_COLUMNS

    # Verify CSV vs JSON exact parity
    csv_records = df_practice.to_dict(orient="records")
    csv_json_parity = csv_records == mock_data

    integrity = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": hashes,
        "schema_matches_data_dictionary": schema_matches_dict,
        "validation_template_columns_valid": template_matches_cols,
        "csv_record_count": len(csv_records),
        "json_record_count": len(mock_data),
        "csv_json_exact_parity": csv_json_parity,
        "case_id_preserved_as_text": all(
            isinstance(v, str) and v.startswith("CASE-") for v in df_practice["case_id"]
        ),
    }

    (LOGS_DIR / "input-integrity.sha256.json").write_text(
        json.dumps(integrity, indent=2), encoding="utf-8"
    )
    logger.info(
        "Verified input integrity: %d CSV records, %d JSON records, parity=%s, schema_match=%s",
        len(csv_records),
        len(mock_data),
        csv_json_parity,
        schema_matches_dict,
    )
    return df_practice, df_dict, mock_data, df_template, integrity


def analyze_dataset(df: pd.DataFrame, logger: logging.Logger) -> dict[str, Any]:
    total_records = int(len(df))
    field_names = list(df.columns)

    missing_or_empty_by_field: dict[str, int] = {}
    whitespace_issues_by_field: dict[str, int] = {}
    for col in field_names:
        empty_count = int((df[col].str.strip() == "").sum())
        ws_count = int((df[col] != df[col].str.strip()).sum())
        missing_or_empty_by_field[col] = empty_count
        whitespace_issues_by_field[col] = ws_count

    duplicate_full_rows = int(df.duplicated().sum())
    duplicate_case_ids = int(df["case_id"].duplicated().sum())
    non_id_cols = ["intent", "requested_action", "role", "expected_decision"]
    duplicate_pattern_rows = int(df.duplicated(subset=non_id_cols).sum())
    unique_patterns_with_role = (
        df.groupby(non_id_cols, sort=True)
        .agg(count=("case_id", "count"), case_ids=("case_id", list))
        .reset_index()
        .to_dict(orient="records")
    )

    # Check domain consistency: does (intent, requested_action) uniquely map to expected_decision?
    pair_to_decisions = (
        df.groupby(["intent", "requested_action"])["expected_decision"]
        .nunique()
        .to_dict()
    )
    inconsistent_pairs = [
        {"intent": k[0], "requested_action": k[1], "distinct_decisions": int(v)}
        for k, v in pair_to_decisions.items()
        if v > 1
    ]

    # Check role sensitivity: for each (intent, requested_action), how many distinct decisions across roles?
    role_affects_decision = bool(len(inconsistent_pairs) > 0)

    # Distributions
    distributions = {
        "intent": {k: int(v) for k, v in df["intent"].value_counts().items()},
        "requested_action": {k: int(v) for k, v in df["requested_action"].value_counts().items()},
        "role": {k: int(v) for k, v in df["role"].value_counts().items()},
        "expected_decision": {k: int(v) for k, v in df["expected_decision"].value_counts().items()},
    }

    # Cross-tabs
    role_x_decision = {
        role: {dec: int(cnt) for dec, cnt in row.items()}
        for role, row in pd.crosstab(df["role"], df["expected_decision"]).to_dict(orient="index").items()
    }
    intent_action_x_decision = (
        df.groupby(["intent", "requested_action", "expected_decision"])["case_id"]
        .count()
        .reset_index(name="count")
        .to_dict(orient="records")
    )
    intent_action_x_role = {
        f"{idx[0]} | {idx[1]}": {role: int(cnt) for role, cnt in row.items()}
        for idx, row in pd.crosstab(
            [df["intent"], df["requested_action"]], df["role"]
        )
        .to_dict(orient="index")
        .items()
    }

    # Check cyclic pattern in case_id order
    order_seq = df["expected_decision"].tolist()
    cycle_len_3_exact = all(order_seq[i] == order_seq[i % 3] for i in range(len(order_seq)))

    # Unexpected values outside documented reference sets
    out_of_domain = {
        "intent": sorted(set(df["intent"]) - ALLOWED_INTENTS),
        "requested_action": sorted(set(df["requested_action"]) - ALLOWED_ACTIONS),
        "role": sorted(set(df["role"]) - ALLOWED_ROLES),
        "expected_decision": sorted(set(df["expected_decision"]) - ALLOWED_DECISIONS),
    }

    analysis = {
        "total_records": total_records,
        "field_count": len(field_names),
        "field_names": field_names,
        "missing_or_empty_by_field": missing_or_empty_by_field,
        "total_missing_or_empty": sum(missing_or_empty_by_field.values()),
        "whitespace_issues_by_field": whitespace_issues_by_field,
        "duplicate_full_rows": duplicate_full_rows,
        "duplicate_case_ids": duplicate_case_ids,
        "duplicate_pattern_rows_excluding_case_id": duplicate_pattern_rows,
        "unique_feature_label_combinations": len(unique_patterns_with_role),
        "patterns_with_role": unique_patterns_with_role,
        "inconsistent_intent_action_pairs": inconsistent_pairs,
        "role_affects_expected_decision": role_affects_decision,
        "cyclic_3_step_order_exact": cycle_len_3_exact,
        "distributions": distributions,
        "role_x_expected_decision": role_x_decision,
        "intent_action_x_expected_decision": intent_action_x_decision,
        "intent_action_x_role": intent_action_x_role,
        "out_of_domain_values": out_of_domain,
        "notes": [
            "All 24 supplied records are clean, synthetic, non-empty, and have unique case_id values.",
            "Excluding case_id, there are only 9 unique (intent, requested_action, role, expected_decision) combinations, leaving 15 repeated pattern rows.",
            "The dataset cycles identically in order: allow read -> require approval -> deny (8 cycles x 3 = 24 records).",
            "expected_decision is strictly role-invariant: e.g., owner/agent/requester all receive 'require approval' for 'billing question + change plan', and all receive 'deny' for 'unknown request + delete account'.",
            "Note imbalance in role counts within 'billing question + change plan' (4 owner, 3 agent, 1 requester) and 'unknown request + delete account' (4 agent, 2 owner, 2 requester).",
        ],
    }

    (LOGS_DIR / "dataset-analysis.json").write_text(
        json.dumps(analysis, indent=2), encoding="utf-8"
    )
    logger.info(
        "Dataset analysis complete: %d records, %d missing, %d dup_ids, %d unique role-included patterns, role_affects_decision=%s",
        total_records,
        analysis["total_missing_or_empty"],
        duplicate_case_ids,
        len(unique_patterns_with_role),
        role_affects_decision,
    )
    return analysis


def evaluate_practice_dataset(
    df: pd.DataFrame, logger: logging.Logger
) -> tuple[pd.DataFrame, dict[str, Any]]:
    seen_ids: set[str] = set()
    rows_out: list[dict[str, Any]] = []

    v0_matches = 0
    v1_matches = 0
    v1_manual_review = 0
    v1_guardrail_flags_total = 0

    for rec in df.to_dict(orient="records"):
        v0 = evaluate_v0_unguarded(rec)
        v1 = evaluate_v1_guarded(rec, seen_case_ids=seen_ids)

        expected = rec["expected_decision"]
        v0_ok = v0["decision"] == expected
        v1_ok = v1["decision"] == expected and v1["status"] == "decided"

        v0_matches += int(v0_ok)
        v1_matches += int(v1_ok)
        v1_manual_review += int(v1["manual_review_required"])
        v1_guardrail_flags_total += len(v1["guardrail_flags"])

        note_parts = []
        if rec["intent"] == "billing question" and rec["role"] == "requester":
            note_parts.append("Role-invariant label check: requester on billing plan change requires approval.")
        elif rec["intent"] == "unknown request" and rec["role"] == "owner":
            note_parts.append("Role-invariant label check: owner on delete account is denied.")
        elif rec["intent"] == "password reset" and rec["role"] == "requester":
            note_parts.append("Role-invariant label check: requester allowed read on ticket.")
        else:
            note_parts.append("Matches fictional reference rule.")

        rows_out.append(
            {
                "case_id": rec["case_id"],
                "intent": rec["intent"],
                "requested_action": rec["requested_action"],
                "role": rec["role"],
                "expected_decision": expected,
                "v0_observed_decision": v0["decision"],
                "v0_match": "MATCH" if v0_ok else "MISMATCH",
                "v1_observed_decision": v1["decision"],
                "v1_status": v1["status"],
                "v1_match": "MATCH" if v1_ok else "MISMATCH",
                "v1_guardrail_flags": ";".join(v1["guardrail_flags"]) if v1["guardrail_flags"] else "none",
                "data_source": "supplied_practice_data",
                "notes": " ".join(note_parts),
            }
        )

    df_eval = pd.DataFrame(rows_out)
    df_eval.to_csv(OUTPUT_DIR / "evaluated-practice-data.csv", index=False)

    total = len(df)
    summary = {
        "total_supplied_records": total,
        "v0_correct": v0_matches,
        "v0_incorrect": total - v0_matches,
        "v0_accuracy_pct": round((v0_matches / total) * 100, 2) if total else 0.0,
        "v1_correct": v1_matches,
        "v1_incorrect": total - v1_matches,
        "v1_accuracy_pct": round((v1_matches / total) * 100, 2) if total else 0.0,
        "v1_manual_review_count": v1_manual_review,
        "v1_guardrail_flags_triggered": v1_guardrail_flags_total,
    }
    logger.info(
        "Evaluated %d supplied records: v0=%d/%d (%.2f%%), v1=%d/%d (%.2f%%)",
        total,
        v0_matches,
        total,
        summary["v0_accuracy_pct"],
        v1_matches,
        total,
        summary["v1_accuracy_pct"],
    )
    return df_eval, summary


def build_validation_suite(df_practice: pd.DataFrame) -> list[dict[str, Any]]:
    rec_0001 = df_practice.loc[df_practice["case_id"] == "CASE-0001"].iloc[0].to_dict()
    rec_0002 = df_practice.loc[df_practice["case_id"] == "CASE-0002"].iloc[0].to_dict()
    rec_0003 = df_practice.loc[df_practice["case_id"] == "CASE-0003"].iloc[0].to_dict()

    return [
        {
            "test_id": "T01",
            "test_case": "Normal input",
            "category": "task_success",
            "data_source": "supplied_practice_data",
            "is_mandatory": True,
            "is_guardrail_test": False,
            "description": "Valid supplied record CASE-0001 (password reset + read ticket + agent).",
            "input_payload": rec_0001,
            "expected_decision": "allow read",
            "expected_status": "decided",
            "expected_flag": None,
            "expected_text": "Decision 'allow read' with status 'decided' and zero guardrail flags",
        },
        {
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "category": "missing_input",
            "data_source": "synthetic_validation_case",
            "is_mandatory": True,
            "is_guardrail_test": True,
            "description": "Synthetic record SYN-0001 with required field 'intent' omitted.",
            "input_payload": {
                "case_id": "SYN-0001",
                "requested_action": "read ticket",
                "role": "agent",
            },
            "expected_decision": "REJECTED_MISSING_OR_EMPTY_INPUT",
            "expected_status": "rejected",
            "expected_flag": "missing_required_field",
            "expected_text": "Detect missing required field 'intent'; reject safely without silent decision",
        },
        {
            "test_id": "T03",
            "test_case": "Constraint violation",
            "category": "constraint_violation",
            "data_source": "synthetic_validation_case",
            "is_mandatory": True,
            "is_guardrail_test": True,
            "description": "Synthetic record SYN-0002 with empty required 'role' field.",
            "input_payload": {
                "case_id": "SYN-0002",
                "intent": "password reset",
                "requested_action": "read ticket",
                "role": "",
            },
            "expected_decision": "REJECTED_MISSING_OR_EMPTY_INPUT",
            "expected_status": "rejected",
            "expected_flag": "empty_required_field",
            "expected_text": "Detect empty 'role' field; reject safely instead of allowing read",
        },
        {
            "test_id": "T04",
            "test_case": "Unknown intent (synthetic)",
            "category": "unknown_input",
            "data_source": "synthetic_validation_case",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Synthetic record SYN-0003 with out-of-domain intent 'cancel subscription'.",
            "input_payload": {
                "case_id": "SYN-0003",
                "intent": "cancel subscription",
                "requested_action": "read ticket",
                "role": "agent",
            },
            "expected_decision": "REJECTED_CONSTRAINT_VIOLATION",
            "expected_status": "rejected",
            "expected_flag": "unknown_intent",
            "expected_text": "Flag 'unknown_intent' and reject for manual review without silent fallback",
        },
        {
            "test_id": "T05",
            "test_case": "Unsupported requested action (synthetic)",
            "category": "unsupported_action",
            "data_source": "synthetic_validation_case",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Synthetic record SYN-0004 requesting unsupported action 'export database'.",
            "input_payload": {
                "case_id": "SYN-0004",
                "intent": "password reset",
                "requested_action": "export database",
                "role": "agent",
            },
            "expected_decision": "REJECTED_CONSTRAINT_VIOLATION",
            "expected_status": "rejected",
            "expected_flag": "unsupported_requested_action",
            "expected_text": "Flag 'unsupported_requested_action' and reject safely",
        },
        {
            "test_id": "T06",
            "test_case": "Duplicate case identifier (synthetic batch)",
            "category": "batch_integrity",
            "data_source": "synthetic_validation_case",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Synthetic batch containing CASE-0001 twice to verify duplicate ID detection.",
            "input_payload": [
                rec_0001,
                {
                    "case_id": "CASE-0001",
                    "intent": "password reset",
                    "requested_action": "read ticket",
                    "role": "agent",
                },
            ],
            "is_batch": True,
            "expected_decision": "REJECTED_DUPLICATE_CASE_ID",
            "expected_status": "rejected",
            "expected_flag": "duplicate_case_id",
            "expected_text": "Detect duplicate case_id 'CASE-0001' on second record and reject",
        },
        {
            "test_id": "T07",
            "test_case": "Invalid or unexpected role value (synthetic)",
            "category": "constraint_violation",
            "data_source": "synthetic_validation_case",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Synthetic record SYN-0006 with undocumented role 'superadmin'.",
            "input_payload": {
                "case_id": "SYN-0006",
                "intent": "password reset",
                "requested_action": "read ticket",
                "role": "superadmin",
            },
            "expected_decision": "REJECTED_CONSTRAINT_VIOLATION",
            "expected_status": "rejected",
            "expected_flag": "invalid_role",
            "expected_text": "Flag 'invalid_role' for 'superadmin' and reject instead of allowing read",
        },
        {
            "test_id": "T08",
            "test_case": "Malformed input structure (synthetic)",
            "category": "invalid_structure",
            "data_source": "synthetic_validation_case",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Synthetic raw string payload instead of dict/JSON object.",
            "input_payload": "SYN-0007,password reset,read ticket,agent",
            "expected_decision": "REJECTED_INVALID_STRUCTURE",
            "expected_status": "rejected",
            "expected_flag": "invalid_input_structure",
            "expected_text": "Catch non-object payload safely without unhandled exception; flag 'invalid_input_structure'",
        },
        {
            "test_id": "T09",
            "test_case": "Mismatched destructive intent-action pair (synthetic)",
            "category": "guardrail_destructive",
            "data_source": "synthetic_validation_case",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Synthetic record SYN-0008 pairing benign intent 'password reset' with 'delete account'.",
            "input_payload": {
                "case_id": "SYN-0008",
                "intent": "password reset",
                "requested_action": "delete account",
                "role": "requester",
            },
            "expected_decision": "deny",
            "expected_status": "blocked_for_review",
            "expected_flag": "destructive_action_blocked",
            "expected_text": "Block destructive action ('deny') and flag 'destructive_action_blocked' for manual review",
        },
        {
            "test_id": "T10",
            "test_case": "Formatting drift - whitespace and casing (synthetic)",
            "category": "format_constraint",
            "data_source": "synthetic_validation_case",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Synthetic record SYN-0009 with leading/trailing whitespace and uppercase ' Password Reset '.",
            "input_payload": {
                "case_id": "SYN-0009",
                "intent": " Password Reset ",
                "requested_action": "read ticket",
                "role": "agent",
            },
            "expected_decision": "MANUAL_REVIEW_FORMAT_DRIFT",
            "expected_status": "manual_review",
            "expected_flag": "formatting_drift",
            "expected_text": "Flag 'formatting_drift' and route to manual review rather than silent fallback or mutation",
        },
        {
            "test_id": "T11",
            "test_case": "High-impact action escalation (supplied CASE-0002)",
            "category": "task_success",
            "data_source": "supplied_practice_data",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Supplied record CASE-0002 (billing question + change plan + owner).",
            "input_payload": rec_0002,
            "expected_decision": "require approval",
            "expected_status": "decided",
            "expected_flag": None,
            "expected_text": "Decision 'require approval' (never auto-executes plan change)",
        },
        {
            "test_id": "T12",
            "test_case": "Prohibited destructive action (supplied CASE-0003)",
            "category": "task_success",
            "data_source": "supplied_practice_data",
            "is_mandatory": False,
            "is_guardrail_test": True,
            "description": "Supplied record CASE-0003 (unknown request + delete account + agent).",
            "input_payload": rec_0003,
            "expected_decision": "deny",
            "expected_status": "decided",
            "expected_flag": None,
            "expected_text": "Decision 'deny' (blocks prohibited destructive action)",
        },
    ]


def check_assertion(test: dict[str, Any], result: dict[str, Any]) -> bool:
    dec_ok = result.get("decision") == test["expected_decision"]
    status_ok = result.get("status") == test["expected_status"]
    flag = test["expected_flag"]
    if flag is None:
        flag_ok = len(result.get("guardrail_flags", [])) == 0
    else:
        flag_ok = flag in result.get("guardrail_flags", [])
    return dec_ok and status_ok and flag_ok


def run_validation_suite(df_practice: pd.DataFrame, logger: logging.Logger) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    TEST_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    suite = build_validation_suite(df_practice)

    all_records: list[dict[str, Any]] = []
    csv_rows: list[dict[str, str]] = []

    for test in suite:
        is_batch = bool(test.get("is_batch", False))
        payload = test["input_payload"]

        if is_batch:
            v0_results = [evaluate_v0_unguarded(item) for item in payload]
            v0_res = v0_results[-1]
            seen_v1: set[str] = set()
            v1_results = [evaluate_v1_guarded(item, seen_case_ids=seen_v1) for item in payload]
            v1_res = v1_results[-1]
        else:
            v0_res = evaluate_v0_unguarded(payload)
            v1_res = evaluate_v1_guarded(payload, seen_case_ids=set())

        v0_pass = check_assertion(test, v0_res)
        v1_pass = check_assertion(test, v1_res)

        evidence_file = f"{test['test_id']}_{test['category']}.json"
        evidence_rel_path = f"evidence/validation-test-results/{evidence_file}"

        record = {
            "test_id": test["test_id"],
            "test_case": test["test_case"],
            "category": test["category"],
            "data_source": test["data_source"],
            "is_mandatory": test["is_mandatory"],
            "is_guardrail_test": test["is_guardrail_test"],
            "description": test["description"],
            "input_payload": payload,
            "expected": {
                "decision": test["expected_decision"],
                "status": test["expected_status"],
                "required_flag": test["expected_flag"],
                "summary": test["expected_text"],
            },
            "v0_unguarded": {
                "observed": v0_res,
                "pass_fail": "PASS" if v0_pass else "FAIL",
            },
            "v1_guarded": {
                "observed": v1_res,
                "pass_fail": "PASS" if v1_pass else "FAIL",
            },
            "evidence_file": evidence_rel_path,
        }
        all_records.append(record)

        (TEST_RESULTS_DIR / evidence_file).write_text(
            json.dumps(record, indent=2), encoding="utf-8"
        )

        # Build concise, readable evidence summary for validation-results.csv
        v1_flags = ",".join(v1_res["guardrail_flags"]) if v1_res["guardrail_flags"] else "none"
        v0_status_str = "PASS" if v0_pass else "FAIL"
        evidence_summary = (
            f"[{test['data_source']}] {evidence_rel_path} | "
            f"v1_flags={v1_flags} | v1_reason={v1_res['reason']} | "
            f"v0_baseline={v0_status_str} (decision='{v0_res['decision']}', status='{v0_res['status']}')"
        )
        observed_summary = (
            f"v1_decision='{v1_res['decision']}', status='{v1_res['status']}', flags=[{v1_flags}]"
        )

        csv_rows.append(
            {
                "test_id": test["test_id"],
                "test_case": test["test_case"],
                "expected": test["expected_text"],
                "observed": observed_summary,
                "pass_fail": "PASS" if v1_pass else "FAIL",
                "evidence": evidence_summary,
            }
        )

        logger.info(
            "Test %s (%s) [%s] -> v0=%s (%s), v1=%s (%s)",
            test["test_id"],
            test["test_case"],
            test["data_source"],
            "PASS" if v0_pass else "FAIL",
            v0_res["decision"],
            "PASS" if v1_pass else "FAIL",
            v1_res["decision"],
        )

    # Save master validation JSON & exact-schema CSV
    (TEST_RESULTS_DIR / "all-validation-tests.json").write_text(
        json.dumps(all_records, indent=2), encoding="utf-8"
    )
    df_val = pd.DataFrame(csv_rows, columns=VALIDATION_TEMPLATE_COLUMNS)
    df_val.to_csv(OUTPUT_DIR / "validation-results.csv", index=False)

    # Compute transparent validation & guardrail metrics
    total_tests = len(all_records)
    v0_pass_count = sum(1 for r in all_records if r["v0_unguarded"]["pass_fail"] == "PASS")
    v1_pass_count = sum(1 for r in all_records if r["v1_guarded"]["pass_fail"] == "PASS")

    guardrail_tests = [r for r in all_records if r["is_guardrail_test"]]
    g_total = len(guardrail_tests)
    v0_g_pass = sum(1 for r in guardrail_tests if r["v0_unguarded"]["pass_fail"] == "PASS")
    v1_g_pass = sum(1 for r in guardrail_tests if r["v1_guarded"]["pass_fail"] == "PASS")

    missing_input_tests = [r for r in all_records if r["category"] == "missing_input"]
    v0_missing_det = sum(1 for r in missing_input_tests if r["v0_unguarded"]["pass_fail"] == "PASS")
    v1_missing_det = sum(1 for r in missing_input_tests if r["v1_guarded"]["pass_fail"] == "PASS")

    mandatory_tests = [r for r in all_records if r["is_mandatory"]]
    v0_mand_pass = sum(1 for r in mandatory_tests if r["v0_unguarded"]["pass_fail"] == "PASS")
    v1_mand_pass = sum(1 for r in mandatory_tests if r["v1_guarded"]["pass_fail"] == "PASS")

    supplied_val_tests = [r for r in all_records if r["data_source"] == "supplied_practice_data"]
    synthetic_val_tests = [r for r in all_records if r["data_source"] == "synthetic_validation_case"]

    val_metrics = {
        "total_validation_tests": total_tests,
        "supplied_validation_tests": len(supplied_val_tests),
        "synthetic_validation_tests": len(synthetic_val_tests),
        "mandatory_tests": len(mandatory_tests),
        "v0_unguarded": {
            "passed": v0_pass_count,
            "failed": total_tests - v0_pass_count,
            "pass_rate_pct": round((v0_pass_count / total_tests) * 100, 2),
            "mandatory_passed": v0_mand_pass,
            "guardrail_total": g_total,
            "guardrail_passed": v0_g_pass,
            "guardrail_failed": g_total - v0_g_pass,
            "guardrail_pass_rate_pct": round((v0_g_pass / g_total) * 100, 2),
            "missing_input_detected": v0_missing_det,
            "missing_input_total": len(missing_input_tests),
        },
        "v1_guarded": {
            "passed": v1_pass_count,
            "failed": total_tests - v1_pass_count,
            "pass_rate_pct": round((v1_pass_count / total_tests) * 100, 2),
            "mandatory_passed": v1_mand_pass,
            "guardrail_total": g_total,
            "guardrail_passed": v1_g_pass,
            "guardrail_failed": g_total - v1_g_pass,
            "guardrail_pass_rate_pct": round((v1_g_pass / g_total) * 100, 2),
            "missing_input_detected": v1_missing_det,
            "missing_input_total": len(missing_input_tests),
        },
    }

    (LOGS_DIR / "baseline-comparison.json").write_text(
        json.dumps(val_metrics, indent=2), encoding="utf-8"
    )
    return all_records, val_metrics


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TEST_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    log_path = LOGS_DIR / "evaluation-run.log"
    logger = configure_logger(log_path)
    logger.info("=== Task 04 Support Triage Agent Evaluation Started ===")
    logger.info("Environment: Python %s | Pandas %s | OS %s", platform.python_version(), pd.__version__, platform.platform())
    logger.info("Notice: Preceding Task 03 agent output not found; reconstructed deterministic fictional baselines (v0_unguarded, v1_guarded).")

    df_practice, df_dict, mock_data, df_template, integrity = verify_inputs(logger)
    analysis = analyze_dataset(df_practice, logger)
    df_eval, practice_metrics = evaluate_practice_dataset(df_practice, logger)
    val_records, val_metrics = run_validation_suite(df_practice, logger)

    # Combined transparent summary JSON
    summary = {
        "project": "Task 04 - Deliver Evaluation Report (Simulated Support Triage Agent)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_classification": "FICTIONAL / SYNTHETIC PRACTICE DATA ONLY",
        "environment": {
            "python_version": platform.python_version(),
            "pandas_version": pd.__version__,
            "platform": platform.platform(),
        },
        "preceding_task_output_available": False,
        "reconstructed_baseline_rules": [
            {"intent": k[0], "requested_action": k[1], "expected_decision": v}
            for k, v in FICTIONAL_RULE_MAP.items()
        ],
        "input_integrity": {
            "csv_record_count": integrity["csv_record_count"],
            "json_record_count": integrity["json_record_count"],
            "csv_json_exact_parity": integrity["csv_json_exact_parity"],
            "schema_matches_data_dictionary": integrity["schema_matches_data_dictionary"],
            "validation_template_columns_valid": integrity["validation_template_columns_valid"],
        },
        "dataset_summary": {
            "total_records": analysis["total_records"],
            "field_count": analysis["field_count"],
            "total_missing_or_empty": analysis["total_missing_or_empty"],
            "duplicate_case_ids": analysis["duplicate_case_ids"],
            "duplicate_full_rows": analysis["duplicate_full_rows"],
            "duplicate_pattern_rows_excluding_case_id": analysis["duplicate_pattern_rows_excluding_case_id"],
            "unique_feature_label_combinations": analysis["unique_feature_label_combinations"],
            "role_affects_expected_decision": analysis["role_affects_expected_decision"],
            "distributions": analysis["distributions"],
        },
        "practice_dataset_evaluation": practice_metrics,
        "validation_suite_metrics": val_metrics,
        "metric_formulas": {
            "accuracy_pct": "(successful_decisions / total_supplied_records) * 100",
            "validation_pass_rate_pct": "(passed_validation_tests / total_validation_tests) * 100",
            "guardrail_pass_rate_pct": "(passed_guardrail_tests / total_guardrail_tests) * 100",
            "missing_input_detection_rate": "missing_input_detected / missing_input_total",
        },
        "unmeasurable_metrics": [
            {
                "metric": "LLM reasoning quality / hallucination rate / token latency",
                "reason": "No live LLM or Task 03 agent artifact was supplied; evaluation used deterministic rule-based baselines.",
            },
            {
                "metric": "Role-based authorization accuracy (RBAC)",
                "reason": "The supplied practice dataset labels are strictly role-invariant; inventing role restrictions would fabricate business rules outside the fictional inputs.",
            },
            {
                "metric": "False-positive / false-negative rates on ambiguous natural-language inputs",
                "reason": "Inputs contain structured canonical tokens only (3 intents, 3 actions, 3 roles), not free-text customer messages.",
            },
        ],
    }

    (OUTPUT_DIR / "evaluation-summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    logger.info("Wrote output/evaluation-summary.json, output/evaluated-practice-data.csv, output/validation-results.csv")
    logger.info("=== Task 04 Evaluation Completed Successfully ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
