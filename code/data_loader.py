import re
import sqlite3
from pathlib import Path

import pandas as pd


class DataLoader:
    """Read-only loader for the Orchestrate marketing challenge dataset."""

    DATABASES = {
        "scopes": "case_scopes.sqlite",
        "ads": "ads.sqlite",
        "ad_limits": "ad_limits.sqlite",
        "deliveries": "delivery_report.sqlite",
        "outcomes": "outcome_reports.sqlite",
        "secondary": "secondary_reports.sqlite",
        "ab_tests": "ab_tests.sqlite",
        "video_segments": "video_segment_metrics.sqlite",
    }

    def __init__(self, dataset_dir="dataset"):
        self.dataset_dir = Path(dataset_dir)
        if not self.dataset_dir.exists():
            raise FileNotFoundError(
                f"Dataset directory not found: {self.dataset_dir}"
            )

        self.requests = pd.read_csv(
            self.dataset_dir / "marketing_requests.csv"
        )

        self.databases = {}
        for key, filename in self.DATABASES.items():
            self.databases[key] = self._load_database(filename)

    def _load_database(self, filename):
        """Load all tables from one SQLite database."""
        path = self.dataset_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Database not found: {path}")

        result = {}

        # SQLite is opened read-only.
        connection = sqlite3.connect(
            f"file:{path.resolve().as_posix()}?mode=ro",
            uri=True
        )

        try:
            tables = connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()

            for (table_name,) in tables:
                result[table_name] = pd.read_sql_query(
                    f'SELECT * FROM "{table_name}"',
                    connection
                )
        finally:
            connection.close()

        return result

    @staticmethod
    def _date_filter(df, cutoff, columns):
        """Keep records whose available date fields are not after cutoff."""
        if df.empty:
            return df.copy()

        result = df.copy()

        for column in columns:
            if column not in result.columns:
                continue

            dates = pd.to_datetime(
                result[column], errors="coerce"
            )

            # A missing date is not automatically treated as confirmed.
            valid = dates.isna() | (dates <= pd.Timestamp(cutoff))
            result = result.loc[valid].copy()

        return result

    def get_request(self, case_id):
        matches = self.requests[
            self.requests["case_id"] == case_id
        ]

        if len(matches) != 1:
            raise ValueError(
                f"Expected one request for {case_id}, found {len(matches)}"
            )

        return matches.iloc[0].to_dict()

    def get_campaign_brief(self, campaign_id):
        """Find the brief by its explicit campaign ID."""
        brief_dir = self.dataset_dir / "campaign_briefs"

        for path in brief_dir.glob("*.md"):
            content = path.read_text(encoding="utf-8")

            if re.search(
                rf"`{re.escape(campaign_id)}`",
                content
            ):
                return {
                    "filename": path.name,
                    "content": content
                }

        return None

    def get_case_evidence(self, case_id):
        """Retrieve the evidence bundle available for one scored case."""
        request = self.get_request(case_id)

        campaign_id = request["campaign_id"]
        cutoff = request["as_of"]

        scopes = self.databases["scopes"]["case_scopes"]
        scopes = scopes[
            scopes["case_id"] == case_id
        ].copy()

        scope_ids = set(scopes["scope_id"].dropna())

        deliveries = self.databases["deliveries"]["delivery_report"]
        deliveries = deliveries[
            deliveries["scope_id"].isin(scope_ids)
        ].copy()
        deliveries = self._date_filter(
            deliveries, cutoff, ["delivery_date"]
        )

        delivery_ids = set(deliveries["delivery_id"].dropna())
        ad_ids = set(deliveries["ad_id"].dropna())

        ads = self.databases["ads"]["ads"]
        ads = ads[
            (ads["campaign_id"] == campaign_id)
            & (ads["ad_source"] == "campaign")
        ].copy()

        # Include ads actually delivered in this case, while keeping
        # peer creatives separate for optional benchmarking.
        peer_ads = self.databases["ads"]["ads"]
        peer_ads = peer_ads[
            (peer_ads["campaign_id"] == campaign_id)
            & (peer_ads["ad_source"] == "peer")
        ].copy()

        ad_limits = self.databases["ad_limits"]["ad_limits"]
        ad_limits = ad_limits[
            ad_limits["scope_id"].isin(scope_ids)
            & ad_limits["ad_id"].isin(ad_ids)
        ].copy()

        ad_limits = self._date_filter(
            ad_limits, cutoff, ["effective_on", "reported_on"]
        )

        outcomes = self.databases["outcomes"]["outcome_reports"]
        outcomes = outcomes[
            outcomes["delivery_id"].isin(delivery_ids)
        ].copy()

        outcomes = self._date_filter(
            outcomes, cutoff, ["reported_on"]
        )

        secondary = self.databases["secondary"]["secondary_reports"]
        secondary = secondary[
            secondary["delivery_id"].isin(delivery_ids)
            & (
                secondary["metric"] == request["secondary_metric"]
            )
        ].copy()

        secondary = self._date_filter(
            secondary, cutoff, ["reported_on"]
        )

        tests = self.databases["ab_tests"]["ab_tests"]
        tests = self._date_filter(
            tests, cutoff, ["reported_on"]
        )

        tests = tests[
            tests["delivery_id"].isin(delivery_ids)
        ].copy()

        video = self.databases["video_segments"]["video_segment_metrics"]
        video = video[
            video["delivery_id"].isin(delivery_ids)
        ].copy()

        video = self._date_filter(
            video, cutoff, ["reported_on"]
        )

        # Attach catalog information to the delivered ads.
        delivered_ads = deliveries.merge(
            self.databases["ads"]["ads"],
            on="ad_id",
            how="left",
            suffixes=("_delivery", "_catalog")
        )

        return {
            "request": request,
            "brief": self.get_campaign_brief(campaign_id),
            "scopes": scopes,
            "deliveries": deliveries,
            "delivered_ads": delivered_ads,
            "client_ads": ads,
            "peer_ads": peer_ads,
            "ad_limits": ad_limits,
            "outcomes": outcomes,
            "secondary_reports": secondary,
            "ab_tests": tests,
            "video_segments": video,
        }


if __name__ == "__main__":
    loader = DataLoader()

    print("Loaded requests:", len(loader.requests))
    print("Loaded databases:", list(loader.databases))

    evidence = loader.get_case_evidence("case_36")

    print("\n========== CASE 36 CHECK ==========")
    print("Campaign:", evidence["request"]["campaign_id"])
    print("Cutoff:", evidence["request"]["as_of"])
    print("Brief found:", evidence["brief"] is not None)
    print("Scopes:", len(evidence["scopes"]))
    print("Deliveries:", len(evidence["deliveries"]))
    print("Client ads:", len(evidence["client_ads"]))
    print("Peer ads:", len(evidence["peer_ads"]))
    print("Outcome reports:", len(evidence["outcomes"]))
    print("Secondary reports:", len(evidence["secondary_reports"]))
    print("A/B test records:", len(evidence["ab_tests"]))
    print("Video segments:", len(evidence["video_segments"]))

    print("\nDelivered ads:")
    print(
        evidence["delivered_ads"][
            ["delivery_id", "ad_id", "brand", "ad_source"]
        ].to_string(index=False)
    )
