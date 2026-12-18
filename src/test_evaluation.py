"""Automated pytest verification suite for Task 04 Evaluation Report."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
EVIDENCE_DIR = BASE_DIR / "evidence"


def test_required_deliverables_exist():
    required = [
        INPUT_DIR / "practice-data.csv",
        INPUT_DIR / "data-dictionary.csv",
        INPUT_DIR / "mock-input.json",
        INPUT_DIR / "validation-template.csv",
        OUTPUT_DIR / "evaluation-report.md",
        OUTPUT_DIR / "evaluation-report.pdf",
        OUTPUT_DIR / "validation-results.csv",
        OUTPUT_DIR / "evaluated-practice-data.csv",
        OUTPUT_DIR / "evaluation-summary.json",
        EVIDENCE_DIR / "evaluation-logs" / "evaluation-run.log",
        EVIDENCE_DIR / "evaluation-logs" / "dataset-analysis.json",
        EVIDENCE_DIR / "evaluation-logs" / "input-integrity.sha256.json",
        EVIDENCE_DIR / "validation-test-results" / "all-validation-tests.json",
        BASE_DIR / "README.md",
    ]
    for path in required:
        assert path.exists(), f"Missing deliverable: {path}"
        assert path.stat().st_size > 0, f"Empty deliverable: {path}"


def test_input_integrity_and_parity():
    integrity = json.loads(
        (EVIDENCE_DIR / "evaluation-logs" / "input-integrity.sha256.json").read_text(encoding="utf-8")
    )
    assert integrity["csv_record_count"] == 24
    assert integrity["json_record_count"] == 24
    assert integrity["csv_json_exact_parity"] is True
    assert integrity["schema_matches_data_dictionary"] is True
    assert integrity["validation_template_columns_valid"] is True
    assert integrity["case_id_preserved_as_text"] is True


def test_evaluated_practice_data_preserves_original_fields():
    df_orig = pd.read_csv(INPUT_DIR / "practice-data.csv", dtype=str, keep_default_na=False)
    df_eval = pd.read_csv(OUTPUT_DIR / "evaluated-practice-data.csv", dtype=str, keep_default_na=False)
    assert len(df_eval) == 24
    orig_cols = ["case_id", "intent", "requested_action", "role", "expected_decision"]
    assert list(df_eval.columns[:5]) == orig_cols
    pd.testing.assert_frame_equal(df_orig[orig_cols], df_eval[orig_cols])
    assert (df_eval["v0_match"] == "MATCH").all()
    assert (df_eval["v1_match"] == "MATCH").all()


def test_validation_results_match_template_and_evidence():
    df_tpl = pd.read_csv(INPUT_DIR / "validation-template.csv", dtype=str, keep_default_na=False)
    df_val = pd.read_csv(OUTPUT_DIR / "validation-results.csv", dtype=str, keep_default_na=False)
    assert list(df_val.columns) == list(df_tpl.columns)
    assert len(df_val) >= 3
    for col in ["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]:
        assert (df_val[col].str.strip() != "").all(), f"Blank value in column {col}"
    # First 3 rows preserve exact template test_id and test_case
    pd.testing.assert_series_equal(df_val["test_id"].iloc[:3], df_tpl["test_id"], check_names=False)
    pd.testing.assert_series_equal(df_val["test_case"].iloc[:3], df_tpl["test_case"], check_names=False)
    # Every pass_fail value is strictly PASS or FAIL
    assert set(df_val["pass_fail"]).issubset({"PASS", "FAIL"})


def test_summary_metrics_match_raw_test_records():
    summary = json.loads((OUTPUT_DIR / "evaluation-summary.json").read_text(encoding="utf-8"))
    tests = json.loads(
        (EVIDENCE_DIR / "validation-test-results" / "all-validation-tests.json").read_text(encoding="utf-8")
    )
    assert len(tests) == summary["validation_suite_metrics"]["total_validation_tests"] == 12
    v0_passed = sum(1 for t in tests if t["v0_unguarded"]["pass_fail"] == "PASS")
    v1_passed = sum(1 for t in tests if t["v1_guarded"]["pass_fail"] == "PASS")
    assert v0_passed == summary["validation_suite_metrics"]["v0_unguarded"]["passed"] == 3
    assert v1_passed == summary["validation_suite_metrics"]["v1_guarded"]["passed"] == 12
    # Guardrail counts
    g_tests = [t for t in tests if t["is_guardrail_test"]]
    v0_g = sum(1 for t in g_tests if t["v0_unguarded"]["pass_fail"] == "PASS")
    v1_g = sum(1 for t in g_tests if t["v1_guarded"]["pass_fail"] == "PASS")
    assert len(g_tests) == 11
    assert v0_g == summary["validation_suite_metrics"]["v0_unguarded"]["guardrail_passed"] == 2
    assert v1_g == summary["validation_suite_metrics"]["v1_guarded"]["guardrail_passed"] == 11


def test_charts_generated():
    expected_charts = [
        "01_dataset_distributions",
        "02_role_decision_heatmap",
        "03_guardrail_comparison",
        "04_validation_matrix",
    ]
    for name in expected_charts:
        svg = EVIDENCE_DIR / "charts" / f"{name}.svg"
        png = EVIDENCE_DIR / "charts" / f"{name}.png"
        assert svg.exists() and svg.stat().st_size > 500
        assert png.exists() and png.stat().st_size > 10000


def test_pdf_header_valid():
    pdf_path = OUTPUT_DIR / "evaluation-report.pdf"
    with pdf_path.open("rb") as f:
        header = f.read(5)
    assert header == b"%PDF-"
