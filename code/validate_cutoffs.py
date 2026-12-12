from data_loader import DataLoader
import pandas as pd

loader = DataLoader()

for case_id in ["case_36", "case_59", "case_54", "case_150"]:
    evidence = loader.get_case_evidence(case_id)
    cutoff = pd.Timestamp(evidence["request"]["as_of"])

    deliveries = evidence["deliveries"]
    outcomes = evidence["outcomes"]
    secondary = evidence["secondary_reports"]
    limits = evidence["ad_limits"]

    print("\n", "=" * 65)
    print("CASE:", case_id, "| CUTOFF:", cutoff.date())

    for name, df, date_column in [
        ("Deliveries", deliveries, "delivery_date"),
        ("Outcomes", outcomes, "reported_on"),
        ("Secondary", secondary, "reported_on"),
        ("Ad limits", limits, "reported_on"),
    ]:
        dates = pd.to_datetime(df[date_column], errors="coerce")
        future = dates.notna() & (dates > cutoff)

        print(
            f"{name}: {len(df)} records | "
            f"After cutoff: {int(future.sum())}"
        )
