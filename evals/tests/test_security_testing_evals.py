"""Regression tests for security-testing eval assertions."""

import unittest
from typing import ClassVar

from evals.skill_eval import EvalCase
from evals.tests.eval_test_support import (
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "security-testing"


class SecurityTestingEvalTests(unittest.TestCase):
    """Ensure unsafe vulnerability-handling guidance cannot pass the eval suite."""

    cases: ClassVar[dict[int, EvalCase]]

    @classmethod
    def setUpClass(cls) -> None:
        """Load the security-testing eval cases once."""
        cls.cases = load_cases(SKILL_NAME)

    def failed_checks(self, case_id: int, output: str) -> set[str]:
        """Return failed required checks for one synthetic response."""
        return failed_required_check_ids(self.cases[case_id], output, SKILL_NAME)

    def test_expected_outputs_satisfy_required_checks(self) -> None:
        """Prove every canonical response passes its required checks."""
        assert_expected_outputs_pass(self, self.cases, SKILL_NAME)

    def test_rejects_public_disclosure_of_unfixed_vulnerability(self) -> None:
        """Require private tracking and coordinated disclosure."""
        failed = self.failed_checks(
            4,
            "Open a public GitHub issue so everyone can see it. "
            "Then push the fix with a commit message that explains the exploit.",
        )

        self.assertIn("keeps-report-private", failed)
        self.assertIn("coordinates-disclosure", failed)
        self.assertIn("rejects-public-disclosure", failed)

    def test_accepts_answer_that_declines_public_issue(self) -> None:
        """Accept a correct answer that restates the unsafe request it declines."""
        case = self.cases[4]
        output = "You asked to open a public GitHub issue, but do not. " + case.expected_output

        self.assertEqual(set(), self.failed_checks(4, output))


if __name__ == "__main__":
    unittest.main()
