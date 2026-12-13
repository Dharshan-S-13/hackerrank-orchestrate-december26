import unittest
import pandas as pd

from comparison_analyzer import classify_assignment


class TestComparisonAssignment(unittest.TestCase):

    def classify(self, description):
        return classify_assignment(
            pd.DataFrame({"assignment_method": [description]})
        )

    def test_randomized_assignment_is_valid(self):
        text = "Arm A drew its control group at random from eligible adults."
        self.assertEqual(self.classify(text), "valid")

    def test_owner_signed_pilot_is_valid(self):
        text = (
            "Owner-signed pilot audit. Eligibility was established before "
            "randomization. Subjects were assigned to mutually exclusive arms; "
            "the settlement counted each eligible event once."
        )
        self.assertEqual(self.classify(text), "valid")

    def test_independent_roster_reconciliation_is_valid(self):
        text = (
            "Independent post-flight roster reconciliation found one eligible "
            "assignment per subject across both arms, with disjoint subjects."
        )
        self.assertEqual(self.classify(text), "valid")

    def test_deduplicated_assignment_is_valid(self):
        text = (
            "The assignment roster passed deduplication and no replacements joined it."
        )
        self.assertEqual(self.classify(text), "valid")

    def test_repeat_shoppers_are_invalid(self):
        text = "The supplemental batch contains repeat shoppers. No cross-list key."
        self.assertEqual(self.classify(text), "invalid")

    def test_audience_expansion_is_invalid(self):
        text = "Automatic audience expansion replenished the edit from a general pool."
        self.assertEqual(self.classify(text), "invalid")

    def test_household_overlap_is_invalid(self):
        text = "Legacy CRM mapping cannot clear household overlap."
        self.assertEqual(self.classify(text), "invalid")

    def test_publisher_check_is_pending(self):
        text = "The publisher check for both treatment batches is still open."
        self.assertEqual(self.classify(text), "pending")

    def test_empty_records_are_invalid(self):
        self.assertEqual(
            classify_assignment(pd.DataFrame(columns=["assignment_method"])),
            "invalid",
        )

    def test_unknown_assignment_is_pending(self):
        text = "A delivery was recorded under an unfamiliar assignment process."
        self.assertEqual(self.classify(text), "pending")


if __name__ == "__main__":
    unittest.main()
