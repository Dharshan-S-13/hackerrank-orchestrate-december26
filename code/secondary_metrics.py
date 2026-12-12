import pandas as pd


def select_secondary_metrics(
    reports,
    delivery_ids,
    metric,
    as_of,
    expected_window_days=None,
):
    """
    Select the latest available report for each delivery
    for the requested secondary metric.
    """
    data = reports.copy()
    data["reported_on"] = pd.to_datetime(
        data["reported_on"], errors="coerce"
    )
    data["numerator"] = pd.to_numeric(
        data["numerator"], errors="coerce"
    )
    data["denominator"] = pd.to_numeric(
        data["denominator"], errors="coerce"
    )
    cutoff = pd.to_datetime(as_of)
    data = data[
        data["delivery_id"].isin(delivery_ids)
        & (data["metric"] == metric)
        & (data["reported_on"] <= cutoff)
    ].copy()

    data = data.sort_values(
        ["reported_on", "report_id"]
    )
    data = data.drop_duplicates(
        subset=["delivery_id"],
        keep="last"
    ).copy()

    data["status"] = "confirmed"
    data.loc[
        data["numerator"].isna(),
        "status"
    ] = "pending"

    invalid = (
        data["numerator"].notna()
        & (
            data["denominator"].isna()
            | (data["denominator"] <= 0)
        )
    )

    if expected_window_days is not None:
        window_days = pd.to_numeric(
            data["window_days"], errors="coerce"
        )
        invalid |= (
            data["numerator"].notna()
            & (window_days != expected_window_days)
        )

    data.loc[invalid, "status"] = "unavailable"
    data["rate_pct"] = (
        data["numerator"]
        / data["denominator"]
        * 100
    )
    data.loc[
        data["status"] != "confirmed",
        "rate_pct"
    ] = float("nan")

    return data


def evaluate_secondary_threshold(metrics, operator, limit):
    """Check whether each confirmed metric satisfies its limit."""

    comparisons = {
        "<=": lambda rate: rate <= limit,
        ">=": lambda rate: rate >= limit,
        "<": lambda rate: rate < limit,
        ">": lambda rate: rate > limit,
        "==": lambda rate: rate == limit,
    }

    if operator not in comparisons:
        raise ValueError(f"Unsupported operator: {operator}")

    result = metrics.copy()

    result["meets_limit"] = result["rate_pct"].apply(
        lambda rate: (
            bool(comparisons[operator](rate))
            if pd.notna(rate)
            else None
        )
    ).astype(object)

    result.loc[
        result["status"] != "confirmed",
        "meets_limit"
    ] = None

    return result