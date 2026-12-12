
from data_loader import DataLoader
import pandas as pd

loader = DataLoader()

secondary = loader.databases["secondary"]["secondary_reports"].copy()
secondary["reported_on"] = pd.to_datetime(
    secondary["reported_on"], errors="coerce"
)
secondary["numerator"] = pd.to_numeric(
    secondary["numerator"], errors="coerce"
)
secondary["denominator"] = pd.to_numeric(
    secondary["denominator"], errors="coerce"
)

for case_id in ["case_36", "case_59", "case_54", "case_150"]:
    request = loader.get_request(case_id)
    evidence = loader.get_case_evidence(case_id)

    cutoff = pd.to_datetime(request["as_of"])
    delivery_ids = evidence["deliveries"]["delivery_id"].unique()

    reports = secondary[
        secondary["delivery_id"].isin(delivery_ids)
        & (secondary["reported_on"] <= cutoff)
    ].copy()

    reports = reports.sort_values(
        ["reported_on", "report_id"]
    )

    latest = reports.drop_duplicates(
        subset=["delivery_id", "metric"],
        keep="last"
    ).copy()

    requested_metric = request["secondary_metric"]
    requested = latest[
        latest["metric"] == requested_metric
    ].copy()

    requested["status"] = "confirmed"

    requested.loc[
        requested["numerator"].isna(),
        "status"
    ] = "pending"

    invalid_denominator = (
        requested["numerator"].notna()
        & (
            requested["denominator"].isna()
            | (requested["denominator"] <= 0)
        )
    )

    requested.loc[
        invalid_denominator,
        "status"
    ] = "unavailable"

    requested["rate_pct"] = (
        requested["numerator"]
        / requested["denominator"]
        * 100
    )

    requested.loc[
        requested["status"] != "confirmed",
        "rate_pct"
    ] = float("nan")

    print("\n" + "=" * 90)
    print(
        f"{case_id} | cutoff: {cutoff.date()} | "
        f"metric: {requested_metric}"
    )
    print(
        f"Limit: {request['secondary_operator']} "
        f"{request['secondary_limit_pct']}%"
    )
    print("=" * 90)

    print(
        requested[
            [
                "report_id",
                "delivery_id",
                "metric",
                "numerator",
                "denominator",
                "window_days",
                "reported_on",
                "status",
                "rate_pct",
            ]
        ].to_string(index=False)
    )

    print("\nPending:", (requested["status"] == "pending").sum())
    print("Confirmed:", (requested["status"] == "confirmed").sum())
    print("Unavailable:", (requested["status"] == "unavailable").sum())
