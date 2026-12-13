import sys
import unittest

sys.path.insert(0, "code")

from data_loader import DataLoader
from primary_outcomes import select_primary_outcomes


class TestPrimaryOutcomes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loader = DataLoader()

    def test_case_43_latest_reconciled_report(self):
        evidence = self.loader.get_case_evidence("case_43")
        request = evidence["request"]
        result = select_primary_outcomes(
            evidence["outcomes"],
            request["success_event"],
            request["as_of"],
        )
        row = result[
            result["delivery_id"] == "delivery_820"
        ].iloc[0]
        self.assertEqual(row["report_id"], "outcome-report_1643")
