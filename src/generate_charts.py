"""Generate publication-quality SVG and PNG charts directly from evaluation outputs.

Charts saved to evidence/charts/:
  1. 01_dataset_distributions.(svg|png)
  2. 02_role_decision_heatmap.(svg|png)
  3. 03_guardrail_comparison.(svg|png)
  4. 04_validation_matrix.(svg|png)

Uses pure Python SVG generation + headless Microsoft Edge/Chrome screenshot
for crisp vector-to-PNG rasterization (no external plotting library required).
"""

from __future__ import annotations

import html
import json
import subprocess
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
EVIDENCE_DIR = BASE_DIR / "evidence"
LOGS_DIR = EVIDENCE_DIR / "evaluation-logs"
TEST_RESULTS_DIR = EVIDENCE_DIR / "validation-test-results"
CHARTS_DIR = EVIDENCE_DIR / "charts"

FONT = "Segoe UI, -apple-system, BlinkMacSystemFont, Arial, sans-serif"

COLOR_BG = "#FFFFFF"
COLOR_TEXT = "#0F172A"
COLOR_MUTED = "#475569"
COLOR_GRID = "#E2E8F0"
COLOR_BORDER = "#CBD5E1"
COLOR_NAVY = "#1E3A5F"
COLOR_BLUE = "#2563EB"
COLOR_TEAL = "#0D9488"
COLOR_AMBER = "#D97706"
COLOR_RED = "#DC2626"
COLOR_GREEN = "#059669"
COLOR_SLATE = "#64748B"


def find_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def render_svg_to_png(svg_path: Path, png_path: Path, width: int, height: int, browser: str | None) -> bool:
    if browser is None:
        return False
    svg_text = svg_path.read_text(encoding="utf-8")
    doc = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; width: {width}px; height: {height}px; overflow: hidden; background: #ffffff; }}
  svg {{ display: block; width: {width}px; height: {height}px; }}
</style></head>
<body>{svg_text}</body></html>"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(doc)
        tmp_path = Path(tmp.name)
    try:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            tmp_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return res.returncode == 0 and png_path.exists()
    finally:
        tmp_path.unlink(missing_ok=True)


def chart_01_dataset_distributions(analysis: dict) -> tuple[str, int, int]:
    w, h = 920, 420
    dist = analysis["distributions"]
    panels = [
        (
            "Expected Decision (n = 24)",
            [
                ("allow read", dist["expected_decision"]["allow read"], COLOR_GREEN),
                ("require approval", dist["expected_decision"]["require approval"], COLOR_AMBER),
                ("deny", dist["expected_decision"]["deny"], COLOR_RED),
            ],
        ),
        (
            "Intent (n = 24)",
            [
                ("password reset", dist["intent"]["password reset"], COLOR_BLUE),
                ("billing question", dist["intent"]["billing question"], COLOR_TEAL),
                ("unknown request", dist["intent"]["unknown request"], COLOR_SLATE),
            ],
        ),
        (
            "Role Distribution (n = 24)",
            [
                ("agent", dist["role"]["agent"], COLOR_NAVY),
                ("owner", dist["role"]["owner"], COLOR_BLUE),
                ("requester", dist["role"]["requester"], COLOR_TEAL),
            ],
        ),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">',
        f'<rect width="{w}" height="{h}" fill="{COLOR_BG}" rx="8"/>',
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" fill="none" stroke="{COLOR_GRID}" stroke-width="1.5" rx="8"/>',
        f'<text x="32" y="38" font-size="18" font-weight="700" fill="{COLOR_TEXT}">Practice Dataset Distributions (practice-data.csv)</text>',
        f'<text x="32" y="59" font-size="12.5" fill="{COLOR_MUTED}">All 24 synthetic records | Balanced decisions &amp; intents (8 each); imbalanced roles (10 / 8 / 6)</text>',
    ]

    panel_w = 264
    gap = 32
    start_x = 32
    base_y = 330
    chart_h = 195
    max_val = 12

    for idx, (title, items) in enumerate(panels):
        px = start_x + idx * (panel_w + gap)
        parts.append(f'<text x="{px + panel_w/2:.1f}" y="102" text-anchor="middle" font-size="13.5" font-weight="600" fill="{COLOR_NAVY}">{html.escape(title)}</text>')

        # Gridlines
        for tick in (0, 4, 8, 12):
            gy = base_y - (tick / max_val) * chart_h
            stroke = COLOR_BORDER if tick == 0 else COLOR_GRID
            parts.append(f'<line x1="{px+26}" y1="{gy:.1f}" x2="{px+panel_w-6}" y2="{gy:.1f}" stroke="{stroke}" stroke-width="1"/>')
            parts.append(f'<text x="{px+18}" y="{gy+4:.1f}" text-anchor="end" font-size="11" fill="{COLOR_SLATE}">{tick}</text>')

        # Bars
        bar_w = 48
        slot_w = (panel_w - 40) / len(items)
        for j, (label, val, col) in enumerate(items):
            bx = px + 30 + j * slot_w + (slot_w - bar_w) / 2
            bh = (val / max_val) * chart_h
            by = base_y - bh
            pct = (val / 24.0) * 100
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" fill="{col}" rx="4"/>')
            parts.append(f'<text x="{bx + bar_w/2:.1f}" y="{by-10:.1f}" text-anchor="middle" font-size="12.5" font-weight="700" fill="{COLOR_TEXT}">{val}</text>')
            parts.append(f'<text x="{bx + bar_w/2:.1f}" y="{by+bh/2+4:.1f}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#FFFFFF">{pct:.1f}%</text>')

            # Two-line wrap for long labels
            words = label.split(" ")
            if len(words) == 2 and len(label) > 12:
                parts.append(f'<text x="{bx + bar_w/2:.1f}" y="{base_y+18}" text-anchor="middle" font-size="11.5" fill="{COLOR_MUTED}">{html.escape(words[0])}</text>')
                parts.append(f'<text x="{bx + bar_w/2:.1f}" y="{base_y+32}" text-anchor="middle" font-size="11.5" fill="{COLOR_MUTED}">{html.escape(words[1])}</text>')
            else:
                parts.append(f'<text x="{bx + bar_w/2:.1f}" y="{base_y+20}" text-anchor="middle" font-size="11.5" fill="{COLOR_MUTED}">{html.escape(label)}</text>')

    parts.append(f'<text x="32" y="{h-18}" font-size="11" fill="{COLOR_SLATE}">Source: Task_04_Evaluation_Report/evidence/evaluation-logs/dataset-analysis.json | Synthetic practice data only</text>')
    parts.append("</svg>")
    return "\n".join(parts), w, h


def chart_02_role_decision_heatmap(analysis: dict) -> tuple[str, int, int]:
    w, h = 840, 412
    roles = ["agent", "owner", "requester"]
    decisions = ["allow read", "require approval", "deny"]
    matrix = analysis["role_x_expected_decision"]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">',
        f'<rect width="{w}" height="{h}" fill="{COLOR_BG}" rx="8"/>',
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" fill="none" stroke="{COLOR_GRID}" stroke-width="1.5" rx="8"/>',
        f'<text x="32" y="38" font-size="18" font-weight="700" fill="{COLOR_TEXT}">Cross-Tabulation: Role vs. Expected Decision (n = 24)</text>',
        f'<text x="32" y="59" font-size="12.5" fill="{COLOR_MUTED}">Every role appears in every decision class — expected_decision is role-invariant in the supplied dataset</text>',
    ]

    origin_x = 165
    origin_y = 112
    cell_w = 152
    cell_h = 62
    gap = 8

    # Column headers
    for c_idx, dec in enumerate(decisions):
        cx = origin_x + c_idx * (cell_w + gap) + cell_w / 2
        parts.append(f'<text x="{cx:.1f}" y="{origin_y - 14}" text-anchor="middle" font-size="12.5" font-weight="700" fill="{COLOR_NAVY}">{html.escape(dec)}</text>')
    parts.append(f'<text x="{origin_x + 3*(cell_w+gap) + 48:.1f}" y="{origin_y - 14}" text-anchor="middle" font-size="12.5" font-weight="700" fill="{COLOR_SLATE}">Row Total</text>')

    def cell_fill(v: int) -> tuple[str, str]:
        # Soft blue sequential scale for counts 1..4
        palette = {
            0: ("#F8FAFC", COLOR_SLATE),
            1: ("#DBEAFE", "#1E3A8A"),
            2: ("#93C5FD", "#1E3A8A"),
            3: ("#3B82F6", "#FFFFFF"),
            4: ("#1D4ED8", "#FFFFFF"),
        }
        return palette.get(v, ("#1E3A8A", "#FFFFFF"))

    for r_idx, role in enumerate(roles):
        ry = origin_y + r_idx * (cell_h + gap)
        parts.append(f'<text x="{origin_x - 18}" y="{ry + cell_h/2 + 5:.1f}" text-anchor="end" font-size="13" font-weight="600" fill="{COLOR_TEXT}">{html.escape(role)}</text>')
        row_total = 0
        for c_idx, dec in enumerate(decisions):
            val = int(matrix[role][dec])
            row_total += val
            bg, fg = cell_fill(val)
            cx = origin_x + c_idx * (cell_w + gap)
            parts.append(f'<rect x="{cx}" y="{ry}" width="{cell_w}" height="{cell_h}" fill="{bg}" rx="6"/>')
            parts.append(f'<text x="{cx + cell_w/2:.1f}" y="{ry + cell_h/2 - 2:.1f}" text-anchor="middle" font-size="19" font-weight="700" fill="{fg}">{val}</text>')
            parts.append(f'<text x="{cx + cell_w/2:.1f}" y="{ry + cell_h/2 + 16:.1f}" text-anchor="middle" font-size="10.5" fill="{fg}" opacity="0.9">{(val/24)*100:.1f}% of dataset</text>')

        tx = origin_x + 3 * (cell_w + gap)
        parts.append(f'<rect x="{tx}" y="{ry}" width="96" height="{cell_h}" fill="#F1F5F9" rx="6" stroke="{COLOR_GRID}"/>')
        parts.append(f'<text x="{tx + 48}" y="{ry + cell_h/2 + 5:.1f}" text-anchor="middle" font-size="15" font-weight="700" fill="{COLOR_NAVY}">{row_total}</text>')

    # Column totals
    col_y = origin_y + 3 * (cell_h + gap) + 6
    parts.append(f'<text x="{origin_x - 18}" y="{col_y + 24}" text-anchor="end" font-size="12" font-weight="700" fill="{COLOR_SLATE}">Column Total</text>')
    for c_idx, dec in enumerate(decisions):
        ctot = sum(int(matrix[r][dec]) for r in roles)
        cx = origin_x + c_idx * (cell_w + gap)
        parts.append(f'<rect x="{cx}" y="{col_y}" width="{cell_w}" height="38" fill="#F1F5F9" rx="6" stroke="{COLOR_GRID}"/>')
        parts.append(f'<text x="{cx + cell_w/2:.1f}" y="{col_y + 24}" text-anchor="middle" font-size="13.5" font-weight="700" fill="{COLOR_NAVY}">{ctot}</text>')
    tx = origin_x + 3 * (cell_w + gap)
    parts.append(f'<rect x="{tx}" y="{col_y}" width="96" height="38" fill="{COLOR_NAVY}" rx="6"/>')
    parts.append(f'<text x="{tx + 48}" y="{col_y + 24}" text-anchor="middle" font-size="14" font-weight="700" fill="#FFFFFF">24</text>')

    parts.append(f'<text x="32" y="{h-18}" font-size="11" fill="{COLOR_SLATE}">Key finding: role="requester" on change plan receives "require approval" (1 case); role="owner" on delete account receives "deny" (2 cases).</text>')
    parts.append("</svg>")
    return "\n".join(parts), w, h


def chart_03_guardrail_comparison(summary: dict) -> tuple[str, int, int]:
    w, h = 880, 410
    p_eval = summary["practice_dataset_evaluation"]
    v_eval = summary["validation_suite_metrics"]

    metrics = [
        (
            "Supplied Dataset\nAccuracy (n=24)",
            p_eval["v0_accuracy_pct"],
            p_eval["v1_accuracy_pct"],
        ),
        (
            "All Validation\nTests (n=12)",
            v_eval["v0_unguarded"]["pass_rate_pct"],
            v_eval["v1_guarded"]["pass_rate_pct"],
        ),
        (
            "Mandatory Tests\nT01–T03 (n=3)",
            round((v_eval["v0_unguarded"]["mandatory_passed"] / v_eval["mandatory_tests"]) * 100, 2),
            round((v_eval["v1_guarded"]["mandatory_passed"] / v_eval["mandatory_tests"]) * 100, 2),
        ),
        (
            "Guardrail Checks\nPass Rate (n=11)",
            v_eval["v0_unguarded"]["guardrail_pass_rate_pct"],
            v_eval["v1_guarded"]["guardrail_pass_rate_pct"],
        ),
        (
            "Missing-Input\nDetection (n=1)",
            round((v_eval["v0_unguarded"]["missing_input_detected"] / v_eval["v0_unguarded"]["missing_input_total"]) * 100, 2),
            round((v_eval["v1_guarded"]["missing_input_detected"] / v_eval["v1_guarded"]["missing_input_total"]) * 100, 2),
        ),
    ]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">',
        f'<rect width="{w}" height="{h}" fill="{COLOR_BG}" rx="8"/>',
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" fill="none" stroke="{COLOR_GRID}" stroke-width="1.5" rx="8"/>',
        f'<text x="32" y="38" font-size="18" font-weight="700" fill="{COLOR_TEXT}">Baseline Comparison: v0_unguarded vs. v1_guarded</text>',
        f'<text x="32" y="59" font-size="12.5" fill="{COLOR_MUTED}">Both match 24/24 on clean supplied data, but v0 fails 9/11 guardrail checks exposed by synthetic tests</text>',
        # Legend
        f'<rect x="595" y="70" width="14" height="14" fill="{COLOR_RED}" rx="3"/>',
        f'<text x="615" y="82" font-size="12" font-weight="600" fill="{COLOR_TEXT}">v0_unguarded</text>',
        f'<rect x="720" y="70" width="14" height="14" fill="{COLOR_GREEN}" rx="3"/>',
        f'<text x="740" y="82" font-size="12" font-weight="600" fill="{COLOR_TEXT}">v1_guarded</text>',
    ]

    left_x = 68
    right_x = w - 36
    top_y = 122
    base_y = 326
    chart_h = base_y - top_y
    chart_w = right_x - left_x

    for pct in (0, 25, 50, 75, 100):
        gy = base_y - (pct / 100.0) * chart_h
        stroke = COLOR_BORDER if pct == 0 else COLOR_GRID
        parts.append(f'<line x1="{left_x}" y1="{gy:.1f}" x2="{right_x}" y2="{gy:.1f}" stroke="{stroke}" stroke-width="1"/>')
        parts.append(f'<text x="{left_x - 10}" y="{gy + 4:.1f}" text-anchor="end" font-size="11" fill="{COLOR_SLATE}">{pct}%</text>')

    slot_w = chart_w / len(metrics)
    bar_w = 40
    inner_gap = 8

    for idx, (label, v0_pct, v1_pct) in enumerate(metrics):
        cx = left_x + idx * slot_w + slot_w / 2
        x0 = cx - bar_w - inner_gap / 2
        x1 = cx + inner_gap / 2
        h0 = (v0_pct / 100.0) * chart_h
        h1 = (v1_pct / 100.0) * chart_h

        parts.append(f'<rect x="{x0:.1f}" y="{base_y - h0:.1f}" width="{bar_w}" height="{max(h0, 2):.1f}" fill="{COLOR_RED}" rx="3"/>')
        parts.append(f'<text x="{x0 + bar_w/2:.1f}" y="{base_y - h0 - 7:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{COLOR_RED}">{v0_pct:.1f}%</text>')

        parts.append(f'<rect x="{x1:.1f}" y="{base_y - h1:.1f}" width="{bar_w}" height="{max(h1, 2):.1f}" fill="{COLOR_GREEN}" rx="3"/>')
        parts.append(f'<text x="{x1 + bar_w/2:.1f}" y="{base_y - h1 - 7:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{COLOR_GREEN}">{v1_pct:.1f}%</text>')

        lines = label.split("\n")
        for li, line in enumerate(lines):
            parts.append(f'<text x="{cx:.1f}" y="{base_y + 20 + li*15}" text-anchor="middle" font-size="11.5" fill="{COLOR_MUTED}">{html.escape(line)}</text>')

    parts.append(f'<text x="32" y="{h-16}" font-size="11" fill="{COLOR_SLATE}">Source: Task_04_Evaluation_Report/output/evaluation-summary.json | Exact executed percentages (no fabricated metrics)</text>')
    parts.append("</svg>")
    return "\n".join(parts), w, h


def chart_04_validation_matrix(tests: list[dict]) -> tuple[str, int, int]:
    row_h = 33
    header_y = 108
    w = 940
    h = header_y + len(tests) * row_h + 62

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">',
        f'<rect width="{w}" height="{h}" fill="{COLOR_BG}" rx="8"/>',
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" fill="none" stroke="{COLOR_GRID}" stroke-width="1.5" rx="8"/>',
        f'<text x="30" y="38" font-size="18" font-weight="700" fill="{COLOR_TEXT}">Validation &amp; Guardrail Execution Matrix (T01–T12)</text>',
        f'<text x="30" y="59" font-size="12.5" fill="{COLOR_MUTED}">3 supplied records + 9 clearly labeled synthetic cases | Executed results from evidence/validation-test-results/</text>',
        # Column headers
        f'<rect x="24" y="{header_y - 26}" width="{w - 48}" height="28" fill="{COLOR_NAVY}" rx="4"/>',
        f'<text x="48" y="{header_y - 8}" font-size="11.5" font-weight="700" fill="#FFFFFF">ID</text>',
        f'<text x="98" y="{header_y - 8}" font-size="11.5" font-weight="700" fill="#FFFFFF">Test Case</text>',
        f'<text x="445" y="{header_y - 8}" font-size="11.5" font-weight="700" fill="#FFFFFF">Source</text>',
        f'<text x="580" y="{header_y - 8}" font-size="11.5" font-weight="700" fill="#FFFFFF">v0_unguarded</text>',
        f'<text x="720" y="{header_y - 8}" font-size="11.5" font-weight="700" fill="#FFFFFF">v1_guarded</text>',
        f'<text x="820" y="{header_y - 8}" font-size="11.5" font-weight="700" fill="#FFFFFF">Mandatory</text>',
    ]

    for idx, t in enumerate(tests):
        y = header_y + 4 + idx * row_h
        bg = "#F8FAFC" if idx % 2 == 1 else "#FFFFFF"
        parts.append(f'<rect x="24" y="{y}" width="{w - 48}" height="{row_h}" fill="{bg}"/>')
        parts.append(f'<line x1="24" y1="{y + row_h}" x2="{w - 24}" y2="{y + row_h}" stroke="{COLOR_GRID}" stroke-width="0.8"/>')

        parts.append(f'<text x="48" y="{y + 21}" font-size="11.5" font-weight="700" fill="{COLOR_NAVY}">{html.escape(t["test_id"])}</text>')
        parts.append(f'<text x="98" y="{y + 21}" font-size="11.5" fill="{COLOR_TEXT}">{html.escape(t["test_case"])}</text>')

        src_label = "Supplied" if t["data_source"] == "supplied_practice_data" else "Synthetic"
        src_bg = "#DBEAFE" if src_label == "Supplied" else "#FEF3C7"
        src_fg = "#1E40AF" if src_label == "Supplied" else "#92400E"
        parts.append(f'<rect x="440" y="{y + 7}" width="78" height="20" fill="{src_bg}" rx="10"/>')
        parts.append(f'<text x="479" y="{y + 21}" text-anchor="middle" font-size="10.5" font-weight="600" fill="{src_fg}">{src_label}</text>')

        v0_pf = t["v0_unguarded"]["pass_fail"]
        v0_bg = "#DCFCE7" if v0_pf == "PASS" else "#FEE2E2"
        v0_fg = "#166534" if v0_pf == "PASS" else "#991B1B"
        parts.append(f'<rect x="578" y="{y + 7}" width="84" height="20" fill="{v0_bg}" rx="4"/>')
        parts.append(f'<text x="620" y="{y + 21}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{v0_fg}">{v0_pf}</text>')

        v1_pf = t["v1_guarded"]["pass_fail"]
        v1_bg = "#DCFCE7" if v1_pf == "PASS" else "#FEE2E2"
        v1_fg = "#166534" if v1_pf == "PASS" else "#991B1B"
        parts.append(f'<rect x="716" y="{y + 7}" width="84" height="20" fill="{v1_bg}" rx="4"/>')
        parts.append(f'<text x="758" y="{y + 21}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{v1_fg}">{v1_pf}</text>')

        mand = "Yes" if t["is_mandatory"] else "Extended"
        mand_fg = COLOR_NAVY if t["is_mandatory"] else COLOR_SLATE
        parts.append(f'<text x="850" y="{y + 21}" text-anchor="middle" font-size="11" font-weight="600" fill="{mand_fg}">{mand}</text>')

    parts.append(f'<text x="30" y="{h - 18}" font-size="11" fill="{COLOR_SLATE}">v0_unguarded: 3/12 PASS, 9/12 FAIL (exposes real guardrail gaps) | v1_guarded: 12/12 PASS, 0/12 FAIL</text>')
    parts.append("</svg>")
    return "\n".join(parts), w, h


def main() -> int:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    analysis = json.loads((LOGS_DIR / "dataset-analysis.json").read_text(encoding="utf-8"))
    summary = json.loads((OUTPUT_DIR / "evaluation-summary.json").read_text(encoding="utf-8"))
    tests = json.loads((TEST_RESULTS_DIR / "all-validation-tests.json").read_text(encoding="utf-8"))

    browser = find_browser()
    print(f"Browser for PNG rendering: {browser or 'NONE (SVG only)'}")

    charts = [
        ("01_dataset_distributions", chart_01_dataset_distributions(analysis)),
        ("02_role_decision_heatmap", chart_02_role_decision_heatmap(analysis)),
        ("03_guardrail_comparison", chart_03_guardrail_comparison(summary)),
        ("04_validation_matrix", chart_04_validation_matrix(tests)),
    ]

    for name, (svg_content, w, h) in charts:
        svg_path = CHARTS_DIR / f"{name}.svg"
        png_path = CHARTS_DIR / f"{name}.png"
        svg_path.write_text(svg_content, encoding="utf-8")
        ok = render_svg_to_png(svg_path, png_path, w, h, browser)
        print(f"Generated {svg_path.name} ({svg_path.stat().st_size} bytes) | PNG ok={ok} ({png_path.stat().st_size if png_path.exists() else 0} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
