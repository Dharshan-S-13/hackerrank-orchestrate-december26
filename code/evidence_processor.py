
from scope_eligibility import filter_eligible_scopes
from primary_outcomes import select_primary_outcomes
from secondary_metrics import (
    select_secondary_metrics,
    evaluate_secondary_threshold,
)
from ad_limits import select_ad_limits


def process_evidence(loader, case_id):

    evidence = loader.get_case_evidence(case_id)

    request = evidence["request"]
    as_of = request["as_of"]

    # 1. Scope eligibility
    eligible_scopes, eligible_deliveries, ineligible_deliveries = (
        filter_eligible_scopes(
            evidence["scopes"],
            evidence["deliveries"],
        )
    )

    delivery_ids = eligible_deliveries["delivery_id"].tolist()

    # 2. Primary outcomes
    primary = select_primary_outcomes(
        evidence["outcomes"],
        request["success_event"],
        as_of,
    )

    primary = primary[
        primary["delivery_id"].isin(delivery_ids)
    ].copy()

    # 3. Secondary metrics
    secondary = select_secondary_metrics(
        evidence["secondary_reports"],
        delivery_ids,
        request["secondary_metric"],
        as_of,
    )

    secondary = evaluate_secondary_threshold(
        secondary,
        request["secondary_operator"],
        request["secondary_limit_pct"],
    )

    # 4. Ad limits
    limits = select_ad_limits(
        evidence["ad_limits"],
        as_of,
    )

    eligible_scope_ids = eligible_scopes["scope_id"].tolist()

    limits = limits[
        limits["scope_id"].isin(eligible_scope_ids)
    ].copy()

    # 5. Return integrated evidence
    return {
        "request": request,
        "brief": evidence["brief"],
        "scopes": evidence["scopes"],
        "deliveries": evidence["deliveries"],
        "outcomes": evidence["outcomes"],
        "secondary_reports": evidence["secondary_reports"],
        "eligible_scopes": eligible_scopes,
        "eligible_deliveries": eligible_deliveries,
        "ineligible_deliveries": ineligible_deliveries,
        "primary_outcomes": primary,
        "secondary_metrics": secondary,
        "ad_limits": limits,
        "client_ads": evidence["client_ads"],
        "peer_ads": evidence["peer_ads"],
        "delivered_ads": evidence["delivered_ads"],
        "ab_tests": evidence["ab_tests"],
        "video_segments": evidence["video_segments"],
    }
