import sys
import unittest

sys.path.insert(0, "code")

from data_loader import DataLoader
from scope_eligibility import filter_eligible_scopes


class TestScopeEligibility(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.loader = DataLoader()

    def get_results(self, case_id):
        evidence = self.loader.get_case_evidence(case_id)
        return filter_eligible_scopes(
            evidence["scopes"],
            evidence["deliveries"],
        )

    def test_case_36_all_deliveries_eligible(self):
        scopes, eligible, ineligible = self.get_results("case_36")
        self.assertEqual(len(eligible), 2)
        self.assertEqual(len(ineligible), 0)

    def test_case_59_excludes_ineligible_delivery(self):
        scopes, eligible, ineligible = self.get_results("case_59")
        self.assertEqual(len(eligible), 2)
        self.assertEqual(len(ineligible), 1)
        self.assertEqual(
            ineligible.iloc[0]["delivery_id"],
            "delivery_833",
        )

    def test_case_54_excludes_ineligible_delivery(self):
        scopes, eligible, ineligible = self.get_results("case_54")
        self.assertEqual(len(eligible), 2)
        self.assertEqual(len(ineligible), 1)
        self.assertEqual(
            ineligible.iloc[0]["delivery_id"],
            "delivery_827",
        )

    def test_case_150_all_three_deliveries_eligible(self):
        scopes, eligible, ineligible = self.get_results("case_150")
        self.assertEqual(len(eligible), 3)
        self.assertEqual(len(ineligible), 0)
        self.assertEqual(eligible["scope_id"].nunique(), 2)


if __name__ == "__main__":
    unittest.main()
