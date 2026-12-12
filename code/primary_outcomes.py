import pandas as pd


# Descriptions that must not be treated as qualifying final outcomes.
INVALID_DESCRIPTION_TERMS = [
    "dashboard placeholder",
    "planning deck",
    "operational dashboard export",
    "provisional browser-session",
    "migration reconciliation pending",
]


def select_primary_outcomes(outcomes, success_event, as_of):
    """
    Select the latest valid numeric primary outcome for each delivery.

    A signed correction replaces an earlier snapshot.
    Repeated reports are never added together.
    """

    required_columns = {
        "report_id",
        "delivery_id",
        "event",
        "stage",
        "count",
        "reported_on",
        "measurement_definition",
    }

    missing = required_columns - set(outcomes.columns)

    if missing:
        raise ValueError(
            f"Missing outcome columns: {sorted(missing)}"
        )

    cutoff = pd.to_datetime(as_of)

    reports = outcomes.copy()

    # Match the exact requested success event.
    reports = reports[
        (reports["event"] == success_event)
        & (reports["stage"] == "outcome")
    ].copy()

    if reports.empty:
        return pd.DataFrame(
            columns=[
                "delivery_id",
                "report_id",
                "count",
                "reported_on",
                "status",
                "measurement_definition",
            ]
        )

    reports["reported_on"] = pd.to_datetime(
        reports["reported_on"], errors="coerce"
    )

    # Only reports available by the decision cutoff.
    reports = reports[
        reports["reported_on"].notna()
        & (reports["reported_on"] <= cutoff)
    ].copy()

    if reports.empty:
        return pd.DataFrame(
            columns=[
                "delivery_id",
                "report_id",
                "count",
                "reported_on",
                "status",
                "measurement_definition",
            ]
        )

    descriptions = (
        reports["measurement_definition"]
        .fillna("")
        .astype(str)
        .str.lower()
    )

    invalid = descriptions.apply(
        lambda description: any(
            term in description
            for term in INVALID_DESCRIPTION_TERMS
        )
    )

    reports = reports[~invalid].copy()

    # A numeric zero is valid. Missing counts are not confirmed outcomes.
    reports["count"] = pd.to_numeric(
        reports["count"], errors="coerce"
    )

    valid = reports[
        reports["count"].notna()
    ].copy()

    if valid.empty:
        return pd.DataFrame(
            columns=[
                "delivery_id",
                "report_id",
                "count",
                "reported_on",
                "status",
                "measurement_definition",
            ]
        )

    # Latest valid report replaces earlier snapshots.
    selected = (
        valid.sort_values(
            ["delivery_id", "reported_on", "report_id"],
            kind="stable"
        )
        .drop_duplicates(
            subset=["delivery_id"],
            keep="last"
        )
        .copy()
    )

    selected["status"] = "confirmed"

    return selected[
        [
            "delivery_id",
            "report_id",
            "count",
            "reported_on",
            "status",
            "measurement_definition",
        ]
    ].reset_index(drop=True)
