import sys
import unittest

sys.path.insert(0, "code")

from data_loader import DataLoader
from evidence_processor import process_evidence
from comparison_analyzer import analyze_comparison


class TestEvidenceProcessor(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.loader = DataLoader()

    def get_result(self, case_id):
        return process_evidence(self.loader, case_id)

    def test_case_36_integrated_evidence(self):
        result = self.get_result("case_36")

        self.assertEqual(len(result["eligible_deliveries"]), 2)
        self.assertEqual(len(result["ineligible_deliveries"]), 0)
        self.assertEqual(len(result["primary_outcomes"]), 2)
        self.assertEqual(len(result["secondary_metrics"]), 2)
        self.assertTrue(result["secondary_metrics"]["meets_limit"].all())

    def test_case_59_integrated_evidence(self):
        result = self.get_result("case_59")

        self.assertEqual(len(result["eligible_deliveries"]), 2)
        self.assertEqual(len(result["ineligible_deliveries"]), 1)
        self.assertEqual(len(result["primary_outcomes"]), 2)
        self.assertEqual(len(result["secondary_metrics"]), 2)
        self.assertEqual(len(result["ad_limits"]), 2)

    def test_case_54_integrated_evidence(self):
        result = self.get_result("case_54")

        self.assertEqual(len(result["eligible_deliveries"]), 2)
        self.assertEqual(len(result["ineligible_deliveries"]), 1)
        self.assertEqual(len(result["primary_outcomes"]), 2)
        self.assertEqual(len(result["secondary_metrics"]), 2)
        self.assertEqual(len(result["ad_limits"]), 2)

    def test_case_150_integrated_evidence(self):
        result = self.get_result("case_150")

        self.assertEqual(len(result["eligible_deliveries"]), 3)
        self.assertEqual(len(result["ineligible_deliveries"]), 0)
        self.assertEqual(len(result["primary_outcomes"]), 3)
        self.assertEqual(len(result["secondary_metrics"]), 3)
        self.assertEqual(len(result["ad_limits"]), 2)

    def test_integrated_evidence_supports_comparison_analysis(self):
        result = self.get_result("case_41")
        comparisons = analyze_comparison(result)

        self.assertEqual(len(comparisons), 1)
        self.assertEqual(comparisons[0]["status"], "analyzed")
        self.assertEqual(comparisons[0]["arms"], ["arm_01", "arm_02"])


if __name__ == "__main__":
    unittest.main()
