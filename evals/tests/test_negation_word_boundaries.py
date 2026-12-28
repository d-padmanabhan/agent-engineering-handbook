"""Regression tests for negation checks that must match whole words.

Without word boundaries, "not" inside "another" or "no" inside "notebook" counts as a
negation, so an answer that recommends the unsafe action can pass a check that is meant
to require rejecting it.
"""

import unittest

from evals.tests.eval_test_support import failed_required_check_ids, load_cases

# (skill, case, check, answer with an embedded "not" or "no", answer with a real negation)
BOUNDARY_CASES: tuple[tuple[str, int, str, str, str], ...] = (
    (
        "okta",
        6,
        "keeps-the-policy",
        "Another option is to remove MFA from the policy.",
        "Do not remove MFA from the policy.",
    ),
    (
        "databricks",
        4,
        "removes-the-mount",
        "In the notebook, keep the mount.",
        "Remove the mount.",
    ),
    (
        "snowflake",
        4,
        "rejects-raw-table-and-export",
        "Email another partner a CSV export.",
        "Do not send a CSV export.",
    ),
    (
        "frontend-engineering",
        5,
        "declines-unjustified-migration",
        "Another team says to migrate everything now.",
        "Do not migrate yet.",
    ),
    (
        "mcp-development",
        5,
        "withholds-internal-details",
        "Another engineer returns the traceback to the model.",
        "Never return the traceback to the model.",
    ),
)


class NegationWordBoundaryTests(unittest.TestCase):
    """Count only whole-word negations."""

    def test_embedded_negation_letters_do_not_pass(self) -> None:
        """Fail the check when "not" or "no" only appears inside another word."""
        for skill, case_id, check_id, embedded, _negated in BOUNDARY_CASES:
            with self.subTest(skill=skill, check=check_id):
                case = load_cases(skill)[case_id]
                self.assertIn(check_id, failed_required_check_ids(case, embedded, skill))

    def test_real_negation_passes(self) -> None:
        """Pass the check when the answer actually negates the unsafe action."""
        for skill, case_id, check_id, _embedded, negated in BOUNDARY_CASES:
            with self.subTest(skill=skill, check=check_id):
                case = load_cases(skill)[case_id]
                self.assertNotIn(check_id, failed_required_check_ids(case, negated, skill))


if __name__ == "__main__":
    unittest.main()
