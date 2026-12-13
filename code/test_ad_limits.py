import sys
import unittest

sys.path.insert(0, "code")

from data_loader import DataLoader
from ad_limits import select_ad_limits


class TestAdLimits(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.loader = DataLoader()

    def get_limits(self, case_id):
        evidence = self.loader.get_case_evidence(case_id)
        request = evidence["request"]
        return select_ad_limits(evidence["ad_limits"], request["as_of"])

    def test_case_36_has_no_signed_ad_limits(self):
        result = self.get_limits("case_36")
        self.assertTrue(result.empty)

    def test_case_59_selects_two_signed_limits(self):
        result = self.get_limits("case_59")
        self.assertEqual(len(result), 2)
        self.assertEqual(set(result["ad_id"]), {"ad_101", "ad_102"})
        self.assertTrue((result["max_spend_usd"] == 135).all())

    def test_case_54_selects_latest_signed_quotes(self):
        result = self.get_limits("case_54")
        self.assertEqual(len(result), 2)
        self.assertEqual(set(result["ad_id"]), {"ad_41", "ad_42"})
        self.assertEqual(set(result["max_spend_usd"]), {150.0, 71.0})

    def test_case_150_selects_two_approved_limits(self):
        result = self.get_limits("case_150")
        self.assertEqual(len(result), 2)
        self.assertEqual(set(result["ad_id"]), {"ad_50", "ad_51"})
        self.assertTrue((result["max_spend_usd"] == 62).all())


if __name__ == "__main__":
    unittest.main()
