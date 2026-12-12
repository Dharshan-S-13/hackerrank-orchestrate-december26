
import pandas as pd

from primary_outcomes import select_primary_outcomes
from secondary_metrics import select_secondary_metrics, evaluate_secondary_threshold
from scope_eligibility import filter_eligible_scopes


INVALID_ASSIGNMENT_TERMS = [
    "repeat shoppers",
    "no cross-list",
    "unlinked roster",
    "cannot be joined",
    "audience expansion",
    "general seattle install pool",
    "high-intent pickup audience",
    "household overlap",
    "legacy crm",
    "returning practice workspaces",
]

PENDING_ASSIGNMENT_TERMS = [
    "browser sessions",
    "publisher check",
    "migration reconciliation pending",
]


def _text(value):
    return "" if pd.isna(value) else str(value).lower()


def classify_assignment(test_records):
    """
    Classify assignment quality separately from outcome measurement.
    Returns: valid, invalid, or pending.
    """
    if test_records.empty:
        return "invalid"

    descriptions = " ".join(
        _text(value)
        for value in test_records["assignment_method"].tolist()
    )

    if any(term in descriptions for term in INVALID_ASSIGNMENT_TERMS):
        return "invalid"

    if any(term in descriptions for term in PENDING_ASSIGNMENT_TERMS):
        return "pending"

    return "valid"


def _latest_primary(evidence, delivery_ids, request):
    selected = select_primary_outcomes(
        evidence["outcomes"],
        request["success_event"],
        request["as_of"],
    )

    selected = selected[
        selected["delivery_id"].isin(delivery_ids)
    ].copy()

    return selected


def _arm_primary(evidence, delivery_ids, request):
    selected = _latest_primary(evidence, delivery_ids, request)

    if selected.empty:
        return {
            "value": None,
            "status": "unavailable",
            "report_ids": [],
        }

    if selected["status"].eq("pending").any():
        return {
            "value": None,
            "status": "pending",
            "report_ids": selected["report_id"].dropna().tolist(),
        }

    reported_ids = set(selected["delivery_id"].tolist())
    missing_ids = set(delivery_ids) - reported_ids
    if missing_ids:
        return {
            "value": None,
            "status": "partial_window",
            "report_ids": selected["report_id"].dropna().tolist(),
            "missing_delivery_ids": sorted(missing_ids),
        }

    return {
        "value": float(selected["count"].sum()),
        "status": "confirmed",
        "report_ids": selected["report_id"].dropna().tolist(),
    }


def _arm_secondary(evidence, delivery_ids, request):
    metric = request["secondary_metric"]

    selected = select_secondary_metrics(
        evidence["secondary_reports"],
        delivery_ids,
        metric,
        request["as_of"],
    )

    if selected.empty:
        return {
            "value": None,
            "status": "unavailable",
            "meets_limit": None,
            "report_ids": [],
        }

    if selected["status"].eq("pending").any():
        return {
            "value": None,
            "status": "pending",
            "meets_limit": None,
            "report_ids": selected["report_id"].dropna().tolist(),
        }

    reported_ids = set(selected["delivery_id"].tolist())
    missing_ids = set(delivery_ids) - reported_ids
    if missing_ids:
        return {
            "value": None,
            "status": "partial_window",
            "meets_limit": None,
            "report_ids": selected["report_id"].dropna().tolist(),
            "missing_delivery_ids": sorted(missing_ids),
        }

    if selected["status"].ne("confirmed").any():
        return {
            "value": None,
            "status": "unavailable",
            "meets_limit": None,
            "report_ids": selected["report_id"].dropna().tolist(),
        }

    # Pool counts across the arm. Do not average delivery percentages.
    numerator = pd.to_numeric(selected["numerator"]).sum()
    denominator = pd.to_numeric(selected["denominator"]).sum()

    if denominator <= 0:
        return {
            "value": None,
            "status": "unavailable",
            "meets_limit": None,
            "report_ids": selected["report_id"].dropna().tolist(),
        }

    rate = float(numerator / denominator * 100)

    threshold = evaluate_secondary_threshold(
        pd.DataFrame({
            "rate_pct": [rate],
            "status": ["confirmed"],
        }),
        request["secondary_operator"],
        request["secondary_limit_pct"],
    )

    meets = threshold["meets_limit"].iloc[0]

    return {
        "value": rate,
        "status": "confirmed",
        "meets_limit": bool(meets) if pd.notna(meets) else None,
        "report_ids": selected["report_id"].dropna().tolist(),
    }


def _arm_cost(deliveries, delivery_ids):
    rows = deliveries[
        deliveries["delivery_id"].isin(delivery_ids)
    ]

    if rows.empty:
        return None

    return float(pd.to_numeric(rows["spend_usd"]).sum())


def _comparison_description(test_records):
    changed = test_records["changed_element"].dropna().astype(str).tolist()
    fixed = test_records["held_fixed"].dropna().astype(str).tolist()

    varied = []
    for description in changed:
        if description not in varied:
            varied.append(description)

    held_fixed = []
    for description in fixed:
        if description not in held_fixed:
            held_fixed.append(description)

    return varied, held_fixed


def _build_finding(status, arm_results, request):
    if status == "unusable":
        return (
            "Assignment evidence indicates overlapping or invalid assignment. "
            "This comparison cannot establish a reliable winning arm."
        )

    if status == "pending":
        return (
            "The comparison has incomplete assignment or measurement evidence. "
            "Available results are provisional and must not be used to declare "
            "a fully verified winner."
        )

    control, treatment = arm_results
    primary_name = request["success_event"]
    secondary_name = request["secondary_metric"]
    control_primary = control["primary"]["value"]
    treatment_primary = treatment["primary"]["value"]
    control_secondary = control["secondary"]["value"]
    treatment_secondary = treatment["secondary"]["value"]
    control_cost = control["cost_per_outcome_usd"]
    treatment_cost = treatment["cost_per_outcome_usd"]
    parts = [
        f"Control ({control['arm_id']}): "
        f"{control_primary:g} {primary_name} outcomes."
    ]
    parts.append(
        f"Treatment ({treatment['arm_id']}): "
        f"{treatment_primary:g} {primary_name} outcomes."
    )
    if control_cost is not None and treatment_cost is not None:
        parts.append(
            f"Cost per outcome changed from "
            f"${control_cost:.2f} to ${treatment_cost:.2f}."
        )
    parts.append(
        f"{secondary_name} changed from "
        f"{control_secondary:.2f}% to {treatment_secondary:.2f}%."
    )
    if (
        control["secondary"]["meets_limit"]
        and treatment["secondary"]["meets_limit"]
    ):
        parts.append("Both arms satisfy the secondary metric limit.")
    elif (
        control["secondary"]["meets_limit"]
        and not treatment["secondary"]["meets_limit"]
    ):
        parts.append(
            "Control satisfies the secondary limit, but treatment violates it. "
            "Treatment is not a fully compliant winner."
        )
    elif (
        not control["secondary"]["meets_limit"]
        and treatment["secondary"]["meets_limit"]
    ):
        parts.append(
            "Treatment satisfies the secondary limit while control violates it."
        )
    else:
        parts.append("Neither arm satisfies the secondary metric limit.")

    return " ".join(parts)


def analyze_comparison(evidence):
    """
    Analyze completed A/B comparisons for one case.

    Returns a list of comparison objects suitable for comparisons_json.
    """
    request = evidence["request"]
    tests = evidence["ab_tests"]

    if tests.empty:
        return []

    results = []
    eligible_scopes, eligible_deliveries, ineligible_deliveries = (
        filter_eligible_scopes(
            evidence["scopes"],
            evidence["deliveries"]
        )
    )
    eligible_delivery_ids = set(
        eligible_deliveries["delivery_id"].tolist()
    )
    for comparison_id, comparison in tests.groupby("comparison_id"):
        arms = comparison.groupby("arm_id")

        if len(arms) != 2:
            continue

        assignment_status = classify_assignment(comparison)

        arm_results = []
        all_arm_delivery_ids = []

        for arm_id, records in arms:
            all_delivery_ids = records["delivery_id"].dropna().tolist()
            delivery_ids = [
                delivery_id
                for delivery_id in all_delivery_ids
                if delivery_id in eligible_delivery_ids
            ]

            all_arm_delivery_ids.extend(delivery_ids)

            deliveries = evidence["deliveries"]
            spend = _arm_cost(deliveries, delivery_ids)

            primary = _arm_primary(
                evidence,
                delivery_ids,
                request,
            )

            secondary = _arm_secondary(
                evidence,
                delivery_ids,
                request,
            )

            cost_per_outcome = None
            if (
                primary["status"] == "confirmed"
                and primary["value"] > 0
                and spend is not None
            ):
                cost_per_outcome = spend / primary["value"]

            arm_results.append({
                "arm_id": str(arm_id),
                "delivery_ids": [str(item) for item in delivery_ids],
                "excluded_delivery_ids": [
                    str(item)
                    for item in all_delivery_ids
                    if item not in eligible_delivery_ids
                ],
                "spend_usd": spend,
                "primary": primary,
                "secondary": secondary,
                "cost_per_outcome_usd": cost_per_outcome,
            })

        varied, held_fixed = _comparison_description(comparison)

        if assignment_status == "invalid":
            status = "unusable"
        elif assignment_status == "pending":
            status = "pending"
        elif any(
            arm["primary"]["status"] != "confirmed"
            or arm["secondary"]["status"] != "confirmed"
            for arm in arm_results
        ):
            status = "pending"
        else:
            status = "analyzed"
        finding = _build_finding(
            status,
            arm_results,
            request,
        )

        results.append({
            "comparison_id": str(comparison_id),
            "status": status,
            "arms": arm_results,
            "varied": varied,
            "held_fixed": held_fixed,
            "finding": finding,
        })

    return results
