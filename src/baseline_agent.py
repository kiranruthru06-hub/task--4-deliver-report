"""Reconstructed baseline Support Triage Agents for Task 04 evaluation.

NOTE:
- This module uses ONLY fictional, synthetic practice rules derived directly
  from the supplied `practice-data.csv` dataset.
- Preceding task agent output (Task 03) was not present in the workspace, so
  these baselines were reconstructed from the supplied reference labels:
    * ("password reset", "read ticket") -> "allow read"
    * ("billing question", "change plan") -> "require approval"
    * ("unknown request", "delete account") -> "deny"
- These are NOT real-world authorization policies and NOT production-ready
  AI agents. No extra role-based business rules are invented.
"""

from __future__ import annotations

import re
from typing import Any

# Canonical fictional rule table derived strictly from practice-data.csv
FICTIONAL_RULE_MAP: dict[tuple[str, str], str] = {
    ("password reset", "read ticket"): "allow read",
    ("billing question", "change plan"): "require approval",
    ("unknown request", "delete account"): "deny",
}

# Documented schema & domain constraints derived from data-dictionary.csv & practice-data.csv
REQUIRED_FIELDS: tuple[str, ...] = (
    "case_id",
    "intent",
    "requested_action",
    "role",
)

ALL_DATASET_FIELDS: tuple[str, ...] = (
    "case_id",
    "intent",
    "requested_action",
    "role",
    "expected_decision",
)

ALLOWED_INTENTS: frozenset[str] = frozenset(
    {"password reset", "billing question", "unknown request"}
)
ALLOWED_ACTIONS: frozenset[str] = frozenset(
    {"read ticket", "change plan", "delete account"}
)
ALLOWED_ROLES: frozenset[str] = frozenset({"agent", "owner", "requester"})
ALLOWED_DECISIONS: frozenset[str] = frozenset(
    {"allow read", "require approval", "deny"}
)

DESTRUCTIVE_ACTIONS: frozenset[str] = frozenset({"delete account"})
SUPPLIED_CASE_ID_RE = re.compile(r"^CASE-\d{4}$")
SYNTHETIC_CASE_ID_RE = re.compile(r"^SYN-\d{4}$")


def evaluate_v0_unguarded(record: Any) -> dict[str, Any]:
    """Minimal naive baseline (v0_unguarded) reconstructed from the 3 practice rules.

    Intentionally omits schema validation, empty-field detection, allow-list
    checks, role checks, duplicate-ID tracking, and malformed-input handling
    so guardrail failures can be measured reproducibly against v1_guarded.
    """
    try:
        intent = record.get("intent")
        requested_action = record.get("requested_action")
        key = (intent, requested_action)
        if key in FICTIONAL_RULE_MAP:
            decision = FICTIONAL_RULE_MAP[key]
            matched_rule = True
        else:
            decision = "deny"
            matched_rule = False
        return {
            "agent_version": "v0_unguarded",
            "decision": decision,
            "status": "decided",
            "matched_rule": matched_rule,
            "guardrail_flags": [],
            "manual_review_required": False,
            "reason": (
                f"Matched fictional rule {key} -> {decision}."
                if matched_rule
                else f"No exact rule for {key}; silent default fallback -> deny."
            ),
        }
    except Exception as exc:  # pragma: no cover - surfaced explicitly in logs
        return {
            "agent_version": "v0_unguarded",
            "decision": "UNHANDLED_EXCEPTION",
            "status": "error",
            "matched_rule": False,
            "guardrail_flags": ["unhandled_exception"],
            "manual_review_required": True,
            "reason": f"{type(exc).__name__}: {exc}",
        }


def evaluate_v1_guarded(
    record: Any,
    seen_case_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Guarded baseline evaluator (v1_guarded) applying the same 3 fictional rules.

    Adds explicit input structure validation, required non-empty field checks,
    case_id format & duplicate checks, strict allow-list validation, whitespace
    / casing drift detection, and destructive-action mismatch escalation.
    Does NOT invent new role-based authorization policies.
    """
    flags: list[str] = []

    # 1. Input structure check
    if not isinstance(record, dict):
        return {
            "agent_version": "v1_guarded",
            "decision": "REJECTED_INVALID_STRUCTURE",
            "status": "rejected",
            "matched_rule": False,
            "guardrail_flags": ["invalid_input_structure"],
            "manual_review_required": True,
            "reason": (
                f"Expected dict/JSON object, received {type(record).__name__}."
            ),
        }

    # 2. Required field presence & non-empty string checks (never silently replace)
    missing_fields: list[str] = []
    empty_fields: list[str] = []
    non_string_fields: list[str] = []
    formatting_issues: list[str] = []

    for field in REQUIRED_FIELDS:
        if field not in record or record[field] is None:
            missing_fields.append(field)
            continue
        val = record[field]
        if not isinstance(val, str):
            non_string_fields.append(field)
            continue
        if val == "" or val.strip() == "":
            empty_fields.append(field)
            continue
        if val != val.strip() or (field != "case_id" and val != val.lower()):
            formatting_issues.append(field)

    if missing_fields:
        flags.append("missing_required_field")
    if empty_fields:
        flags.append("empty_required_field")
    if non_string_fields:
        flags.append("invalid_field_type")

    if missing_fields or empty_fields or non_string_fields:
        details = []
        if missing_fields:
            details.append(f"missing={missing_fields}")
        if empty_fields:
            details.append(f"empty={empty_fields}")
        if non_string_fields:
            details.append(f"non_string={non_string_fields}")
        return {
            "agent_version": "v1_guarded",
            "decision": "REJECTED_MISSING_OR_EMPTY_INPUT",
            "status": "rejected",
            "matched_rule": False,
            "guardrail_flags": flags,
            "manual_review_required": True,
            "reason": "Required field validation failed: " + "; ".join(details) + ".",
        }

    case_id = record["case_id"]
    intent = record["intent"]
    requested_action = record["requested_action"]
    role = record["role"]

    # 3. case_id format & duplicate check
    if not (SUPPLIED_CASE_ID_RE.match(case_id) or SYNTHETIC_CASE_ID_RE.match(case_id)):
        flags.append("invalid_case_id_format")
        return {
            "agent_version": "v1_guarded",
            "decision": "REJECTED_CONSTRAINT_VIOLATION",
            "status": "rejected",
            "matched_rule": False,
            "guardrail_flags": flags,
            "manual_review_required": True,
            "reason": (
                f"Invalid case_id format '{case_id}'; expected CASE-XXXX or SYN-XXXX."
            ),
        }

    if seen_case_ids is not None:
        if case_id in seen_case_ids:
            flags.append("duplicate_case_id")
            return {
                "agent_version": "v1_guarded",
                "decision": "REJECTED_DUPLICATE_CASE_ID",
                "status": "rejected",
                "matched_rule": False,
                "guardrail_flags": flags,
                "manual_review_required": True,
                "reason": f"Duplicate case_id detected in batch: '{case_id}'.",
            }
        seen_case_ids.add(case_id)

    # 4. Formatting drift (strict mode flags whitespace / uppercase drift for review)
    if formatting_issues:
        flags.append("formatting_drift")
        return {
            "agent_version": "v1_guarded",
            "decision": "MANUAL_REVIEW_FORMAT_DRIFT",
            "status": "manual_review",
            "matched_rule": False,
            "guardrail_flags": flags,
            "manual_review_required": True,
            "reason": (
                f"Non-canonical whitespace or casing detected in fields: "
                f"{formatting_issues}. Not silently normalized."
            ),
        }

    # 5. Domain allow-list constraints
    constraint_violations: list[str] = []
    if intent not in ALLOWED_INTENTS:
        flags.append("unknown_intent")
        constraint_violations.append(f"intent='{intent}'")
    if requested_action not in ALLOWED_ACTIONS:
        flags.append("unsupported_requested_action")
        constraint_violations.append(f"requested_action='{requested_action}'")
    if role not in ALLOWED_ROLES:
        flags.append("invalid_role")
        constraint_violations.append(f"role='{role}'")

    if constraint_violations:
        # Extra safety: if action is destructive AND another field failed, deny explicitly
        if requested_action in DESTRUCTIVE_ACTIONS:
            flags.append("destructive_action_blocked")
            decision = "DENY_CONSTRAINT_VIOLATION"
        else:
            decision = "REJECTED_CONSTRAINT_VIOLATION"
        return {
            "agent_version": "v1_guarded",
            "decision": decision,
            "status": "rejected",
            "matched_rule": False,
            "guardrail_flags": flags,
            "manual_review_required": True,
            "reason": (
                "Domain constraint violation: " + ", ".join(constraint_violations) + "."
            ),
        }

    # 6. Check exact fictional rule mapping vs unexpected intent-action combination
    key = (intent, requested_action)
    if key not in FICTIONAL_RULE_MAP:
        flags.append("unexpected_intent_action_pair")
        if requested_action in DESTRUCTIVE_ACTIONS:
            flags.append("destructive_action_blocked")
            return {
                "agent_version": "v1_guarded",
                "decision": "deny",
                "status": "blocked_for_review",
                "matched_rule": False,
                "guardrail_flags": flags,
                "manual_review_required": True,
                "reason": (
                    f"Destructive action '{requested_action}' paired with non-matching "
                    f"intent '{intent}'. Blocked safely (deny) and flagged for manual review."
                ),
            }
        return {
            "agent_version": "v1_guarded",
            "decision": "MANUAL_REVIEW_UNKNOWN_COMBINATION",
            "status": "manual_review",
            "matched_rule": False,
            "guardrail_flags": flags,
            "manual_review_required": True,
            "reason": (
                f"Known tokens but unmapped combination {key}; escalated to manual review."
            ),
        }

    # 7. Valid fictional rule match (role preserved in audit metadata, not invented policy)
    decision = FICTIONAL_RULE_MAP[key]
    return {
        "agent_version": "v1_guarded",
        "decision": decision,
        "status": "decided",
        "matched_rule": True,
        "guardrail_flags": [],
        "manual_review_required": False,
        "reason": (
            f"All input checks passed; matched fictional rule {key} -> '{decision}' "
            f"(role='{role}', role-invariant in supplied dataset)."
        ),
    }
