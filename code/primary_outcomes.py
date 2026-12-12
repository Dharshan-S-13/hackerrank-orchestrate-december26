import pandas as pd


INVALID_DESCRIPTION_TERMS = [
    "dashboard placeholder",
    "planning deck",
    "operational dashboard export",
    "provisional browser-session",
    "migration reconciliation pending",
]


def select_primary_outcomes(outcomes, success_event, as_of):
    """
    Select the latest report available by the decision cutoff.

    Numeric count, including zero: confirmed.
    Missing count: pending.
    Later reports replace earlier snapshots.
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

    reports = outcomes.copy()

    reports = reports[
        (reports["event"] == success_event)
        & (reports["stage"] == "outcome")
    ].copy()

    if reports.empty:
        return pd.DataFrame(columns=[
            "delivery_id", "report_id", "count",
            "reported_on", "status", "measurement_definition"
        ])

    reports["reported_on"] = pd.to_datetime(
        reports["reported_on"], errors="coerce"
    )

    cutoff = pd.to_datetime(as_of)

    reports = reports[
        reports["reported_on"].notna()
        & (reports["reported_on"] <= cutoff)
    ].copy()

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

    if reports.empty:
        return pd.DataFrame(columns=[
            "delivery_id", "report_id", "count",
            "reported_on", "status", "measurement_definition"
        ])

    reports["count"] = pd.to_numeric(
        reports["count"], errors="coerce"
    )

    reports["_report_order"] = pd.to_numeric(
        reports["report_id"]
        .astype(str)
        .str.extract(r"(\d+)$")[0],
        errors="coerce",
    )

    # Select latest report BEFORE classifying its count.
    selected = (
        reports.sort_values(
            ["delivery_id", "reported_on", "_report_order"],
            kind="stable",
        )
        .drop_duplicates(
            subset=["delivery_id"],
            keep="last",
        )
        .copy()
    )

    selected["status"] = selected["count"].apply(
        lambda value: "pending" if pd.isna(value) else "confirmed"
    )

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
