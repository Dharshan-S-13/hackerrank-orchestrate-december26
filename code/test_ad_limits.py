
import sys
sys.path.insert(0, "code")

from data_loader import DataLoader
from ad_limits import select_ad_limits

loader = DataLoader()

for case_id in ["case_36", "case_59", "case_54", "case_150"]:

    evidence = loader.get_case_evidence(case_id)
    request = loader.get_request(case_id)

    limits = select_ad_limits(
        evidence["ad_limits"],
        request["as_of"]
    )

    print("\n" + "=" * 100)
    print("CASE:", case_id)
    print("AS OF:", request["as_of"])
    print("=" * 100)

    if limits.empty:
        print("No valid ad-specific limits found.")
    else:
        columns = [
            "limit_id",
            "scope_id",
            "ad_id",
            "max_spend_usd",
            "remaining_capacity",
            "effective_on",
            "reported_on",
            "reason"
        ]

        print(limits[columns].to_string(index=False))

    print("Selected limit count:", len(limits))
