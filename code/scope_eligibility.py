
import pandas as pd


def filter_eligible_scopes(scopes, deliveries):
    """
    Separate eligible scopes and deliveries from ineligible ones.

    A delivery is eligible only when its associated scope
    has eligible == 1.
    """

    scope_data = scopes.copy()
    delivery_data = deliveries.copy()

    scope_data["eligible"] = pd.to_numeric(
        scope_data["eligible"], errors="coerce"
    )

    if scope_data["scope_id"].duplicated().any():
        raise ValueError("Duplicate scope_id found")

    delivery_data = delivery_data.merge(
        scope_data[
            ["scope_id", "eligible", "max_spend_usd"]
        ],
        on="scope_id",
        how="left",
        validate="many_to_one",
        suffixes=("", "_scope"),
    )

    delivery_data["scope_eligible"] = (
        delivery_data["eligible"].eq(1)
    )

    eligible_scopes = scope_data[
        scope_data["eligible"].eq(1)
    ].copy()

    eligible_deliveries = delivery_data[
        delivery_data["scope_eligible"]
    ].copy()

    ineligible_deliveries = delivery_data[
        ~delivery_data["scope_eligible"]
    ].copy()

    return (
        eligible_scopes,
        eligible_deliveries,
        ineligible_deliveries,
    )
