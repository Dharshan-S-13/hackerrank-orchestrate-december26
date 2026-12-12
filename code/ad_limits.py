
import pandas as pd


def select_ad_limits(ad_limits, as_of):
    """
    Select the latest valid ad limit for each scope and ad.

    Rules:
    1. effective_on must be on or before as_of.
    2. reported_on must be on or before as_of.
    3. Keep the latest valid version for each scope_id/ad_id.
    4. Preserve max_spend_usd, remaining_capacity and reason.
    5. An empty result means no ad-specific restriction was found.
       It does not mean the ad is automatically ineligible.
    """

    if ad_limits.empty:
        return ad_limits.copy()

    data = ad_limits.copy()

    data["effective_on"] = pd.to_datetime(
        data["effective_on"], errors="coerce"
    )
    data["reported_on"] = pd.to_datetime(
        data["reported_on"], errors="coerce"
    )

    cutoff = pd.to_datetime(as_of)

    # Keep only records valid and known by the cutoff.
    data = data[
        data["effective_on"].notna()
        & data["reported_on"].notna()
        & (data["effective_on"] <= cutoff)
        & (data["reported_on"] <= cutoff)
    ].copy()

    if data.empty:
        return data

    # Use the numeric suffix of limit_id to break date ties.
    data["limit_number"] = pd.to_numeric(
        data["limit_id"].str.extract(r"(\d+)$")[0],
        errors="coerce"
    )

    # Latest valid record for each scope and ad.
    data = data.sort_values(
        ["effective_on", "reported_on", "limit_number"]
    )

    latest = data.drop_duplicates(
        subset=["scope_id", "ad_id"],
        keep="last"
    )

    return latest.drop(columns=["limit_number"]).reset_index(drop=True)
