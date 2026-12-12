from data_loader import DataLoader
from secondary_metrics import (
    select_secondary_metrics,
    evaluate_secondary_threshold,
)

loader = DataLoader()

for case_id in ["case_36", "case_59", "case_54", "case_150"]:
    request = loader.get_request(case_id)
    evidence = loader.get_case_evidence(case_id)
    reports = loader.databases["secondary"]["secondary_reports"]
    result = select_secondary_metrics(
        reports=reports,
        delivery_ids=evidence["deliveries"]["delivery_id"].unique(),
        metric=request["secondary_metric"],
        as_of=request["as_of"],
        expected_window_days={
            "case_36": 3,
            "case_59": 3,
            "case_54": 7,
            "case_150": 3,
        }[case_id],
    )
    result = evaluate_secondary_threshold(
        result,
        request["secondary_operator"],
        request["secondary_limit_pct"],
    )

    print("\n" + "=" * 85)
    print("CASE:", case_id)
    print("METRIC:", request["secondary_metric"])
    print("=" * 85)
    print(
        result[
            [
                "delivery_id",
                "report_id",
                "metric",
                "numerator",
                "denominator",
                "window_days",
                "reported_on",
                "status",
                "rate_pct",
                "meets_limit",
            ]
        ].to_string(index=False)
    )

    print("\nPending:", (result["status"] == "pending").sum())
    print("Confirmed:", (result["status"] == "confirmed").sum())
    print("Unavailable:", (result["status"] == "unavailable").sum())
