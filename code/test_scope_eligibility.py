
from data_loader import DataLoader
from scope_eligibility import filter_eligible_scopes

loader = DataLoader()

for case_id in ["case_36", "case_59", "case_54", "case_150"]:

    evidence = loader.get_case_evidence(case_id)

    eligible_scopes, eligible_deliveries, ineligible_deliveries = (
        filter_eligible_scopes(
            evidence["scopes"],
            evidence["deliveries"],
        )
    )

    print("\n" + "=" * 85)
    print("CASE:", case_id)
    print("=" * 85)

    print("\nELIGIBLE SCOPES:")
    print(
        eligible_scopes[
            ["scope_id", "country", "region", "max_spend_usd"]
        ].to_string(index=False)
    )

    print("\nELIGIBLE DELIVERIES:")
    print(
        eligible_deliveries[
            ["delivery_id", "scope_id", "ad_id", "spend_usd"]
        ].to_string(index=False)
    )

    print("\nINELIGIBLE DELIVERIES:")
    if ineligible_deliveries.empty:
        print("None")
    else:
        print(
            ineligible_deliveries[
                ["delivery_id", "scope_id", "ad_id"]
            ].to_string(index=False)
        )

    print("\nEligible delivery count:", len(eligible_deliveries))
    print("Ineligible delivery count:", len(ineligible_deliveries))
