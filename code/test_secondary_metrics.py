import sys
import unittest

import pandas as pd

sys.path.insert(0, "code")

from data_loader import DataLoader
from secondary_metrics import (
    evaluate_secondary_threshold,
    select_secondary_metrics,
)


class TestSecondaryMetrics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loader = DataLoader()

    def get_metrics(self, case_id):
        request = self.loader.get_request(case_id)
        evidence = self.loader.get_case_evidence(case_id)
        expected_windows = {
            "case_36": 3,
            "case_59": 3,
            "case_54": 7,
            "case_150": 3,
        }
        reports = self.loader.databases["secondary"]["secondary_reports"]
        result = select_secondary_metrics(
            reports=reports,
            delivery_ids=evidence["deliveries"]["delivery_id"].unique(),
            metric=request["secondary_metric"],
            as_of=request["as_of"],
            expected_window_days=expected_windows[case_id],
        )
        return evaluate_secondary_threshold(
            result,
            request["secondary_operator"],
            request["secondary_limit_pct"],
        )

    def assert_case_metrics(self, case_id, expected_rates):
        result = self.get_metrics(case_id)

        self.assertEqual(len(result), len(expected_rates))
        self.assertEqual(
            set(result["delivery_id"]),
            set(expected_rates),
        )
        self.assertTrue(result["status"].eq("confirmed").all())

        for delivery_id, expected_rate in expected_rates.items():
            row = result[result["delivery_id"] == delivery_id].iloc[0]
            self.assertAlmostEqual(
                row["rate_pct"],
                expected_rate,
                places=5,
            )
            self.assertTrue(bool(row["meets_limit"]))

    def test_case_36_rates_and_thresholds(self):
        self.assert_case_metrics("case_36", {
            "delivery_2372": 3.614458,
            "delivery_2373": 3.846154,
        })

    def test_case_59_rates_and_thresholds(self):
        self.assert_case_metrics("case_59", {
            "delivery_831": 5.882353,
            "delivery_832": 6.185567,
            "delivery_833": 5.376344,
        })

    def test_case_54_rates_and_thresholds(self):
        self.assert_case_metrics("case_54", {
            "delivery_825": 7.627119,
            "delivery_826": 7.407407,
            "delivery_827": 7.017544,
        })

    def test_case_150_rates_and_thresholds(self):
        self.assert_case_metrics("case_150", {
            "delivery_1414": 5.882353,
            "delivery_1415": 5.454545,
            "delivery_1416": 5.426357,
        })

    def test_threshold_false_and_pending_results(self):
        metrics = pd.DataFrame({
            "status": [
                "confirmed",
                "confirmed",
                "pending",
                "unavailable",
            ],
            "rate_pct": [12.0, 8.0, float("nan"), float("nan")],
        })

        result = evaluate_secondary_threshold(metrics, "<=", 10)

        self.assertEqual(
            result["meets_limit"].tolist(),
            [False, True, None, None],
        )
