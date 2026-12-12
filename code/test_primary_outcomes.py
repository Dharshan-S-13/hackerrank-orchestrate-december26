from data_loader import DataLoader
from primary_outcomes import select_primary_outcomes

loader = DataLoader()

case_ids = ["case_36", "case_59", "case_54", "case_150"]

for case_id in case_ids:
    evidence = loader.get_case_evidence(case_id)
    request = evidence["request"]

    result = select_primary_outcomes(
        outcomes=evidence["outcomes"],
        success_event=request["success_event"],
        as_of=request["as_of"],
    )

    print("\n" + "=" * 75)
    print("CASE:", case_id)
    print("SUCCESS EVENT:", request["success_event"])
    print("=" * 75)

    if result.empty:
        print("No confirmed numeric outcomes found.")
    else:
        print(
            result[
                ["delivery_id", "report_id", "count", "status"]
            ].to_string(index=False)
        )
