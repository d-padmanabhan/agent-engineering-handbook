"""Regression tests for checks that must accept inflected forms of required terms.

A plain contains check for "retry" fails an answer that says "retries", and "body"
fails "bodies". These checks use regex lookaheads so every required term is still
present while plural and past-tense forms pass.
"""

import unittest

from evals.tests.eval_test_support import failed_required_check_ids, load_cases

# (skill, case, check, answer using an inflected form, word to remove from that answer)
INFLECTION_CASES: tuple[tuple[str, int, str, str, str], ...] = (
    (
        "zero-trust",
        1,
        "runs-reality-check",
        "Quota is finite, latency adds up, retries at every layer amplify load, cost scales with "
        "traffic, and the engine is not highly available.",
        "retries",
    ),
    (
        "system-design",
        3,
        "finds-chain-risks",
        "Every client retries twice, which adds latency, lowers availability, and widens the blast radius.",
        "retries",
    ),
    (
        "service-resilience",
        6,
        "measures-resilience-outcomes",
        "Track deadline misses, queue age, how often calls were retried, and user-visible errors.",
        "retried",
    ),
    (
        "observability",
        6,
        "bounds-pipeline-resources",
        "Bound memory and disk for the queue, cap item age, and limit retries.",
        "retries",
    ),
    (
        "kubernetes-containers",
        6,
        "allows-bounded-conflict-handling",
        "Re-read the object and allow bounded retries on a resourceVersion conflict.",
        "retries",
    ),
    (
        "typescript-javascript",
        3,
        "hardens-server",
        "Restrict CORS, cap request bodies, pass an AbortSignal to fetch, and add graceful shutdown.",
        "bodies",
    ),
)


class CheckInflectionTests(unittest.TestCase):
    """Accept inflected required terms without dropping the requirement."""

    def test_inflected_terms_pass(self) -> None:
        """Pass the check when the answer uses a plural or past-tense form."""
        for skill, case_id, check_id, answer, _word in INFLECTION_CASES:
            with self.subTest(skill=skill, check=check_id):
                case = load_cases(skill)[case_id]
                self.assertNotIn(check_id, failed_required_check_ids(case, answer, skill))

    def test_removing_the_term_still_fails(self) -> None:
        """Fail the check when the inflected term is missing entirely."""
        for skill, case_id, check_id, answer, word in INFLECTION_CASES:
            with self.subTest(skill=skill, check=check_id):
                case = load_cases(skill)[case_id]
                stripped = answer.replace(word, "requests")
                self.assertIn(check_id, failed_required_check_ids(case, stripped, skill))


if __name__ == "__main__":
    unittest.main()
