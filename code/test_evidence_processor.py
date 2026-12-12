
import sys
sys.path.insert(0, "code")

from data_loader import DataLoader
from evidence_processor import process_evidence

loader = DataLoader()

for case_id in ["case_36", "case_59", "case_54", "case_150"]:

    result = process_evidence(loader, case_id)

    print("\n" + "=" * 90)
    print("CASE:", case_id)
    print("=" * 90)

    print("\nEligible deliveries:")
    print(len(result["eligible_deliveries"]))

    print("\nIneligible deliveries:")
    print(len(result["ineligible_deliveries"]))

    print("\nPrimary outcomes:")
    if result["primary_outcomes"].empty:
        print("None")
    else:
        print(result["primary_outcomes"][
            ["delivery_id", "report_id", "count", "status"]
        ].to_string(index=False))

    print("\nSecondary metrics:")
    if result["secondary_metrics"].empty:
        print("None")
    else:
        print(result["secondary_metrics"][
            ["delivery_id", "rate_pct", "status", "meets_limit"]
        ].to_string(index=False))

    print("\nAd limits:")
    print(len(result["ad_limits"]))

    print("\nClient ads:")
    print(len(result["client_ads"]))

    print("\nPeer ads:")
    print(len(result["peer_ads"]))
