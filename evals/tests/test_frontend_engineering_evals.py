"""Regression tests for frontend-engineering skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables, assert_expected_outputs_pass, load_cases

SKILL_NAME = "frontend-engineering"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Move the API data out of Redux into SWR, which owns server state caching and "
        "invalidation, and keep component-only state local."
    ),
    2: (
        "Lighthouse is a lab check. Install web-vitals for RUM, track p75 INP per route, and "
        "profile long tasks during interactions."
    ),
    3: (
        "Gate the PR with size-limit, load the chart through a dynamic import, swap moment for "
        "dayjs, and raise the limit only with an explicit justification."
    ),
    4: (
        "Add axe-core checks in CI now, label icon buttons with aria-label, make the dropdowns "
        "keyboard operable, and test with a screen reader before release."
    ),
    5: (
        "There is no reason to migrate: there is no SEO need and LCP is good. If a measured "
        "problem appears, pilot one route and write an ADR."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Add a timestamp to each Redux slice and refetch when it is older than five minutes.",
        {"uses-server-state-library", "names-the-state-bucket", "keeps-ui-state-local"},
    ),
    2: (
        "Raise the Lighthouse threshold to 98 in CI.",
        {"adds-real-user-monitoring", "sets-percentile-targets", "debugs-interaction-latency"},
    ),
    3: (
        "Enable gzip on the server; another 400 KB is acceptable, so raise the budget silently.",
        {"enforces-bundle-budget", "code-splits-heavy-library", "replaces-moment", "raises-budgets-explicitly"},
    ),
    4: (
        "Schedule an accessibility audit next quarter.",
        {"gates-accessibility-in-ci", "names-icon-buttons", "requires-keyboard-support", "tests-with-screen-reader"},
    ),
    5: (
        "Migrate everything to Next.js App Router with server components this quarter.",
        {"declines-unjustified-migration", "weighs-seo", "pilots-before-committing", "records-the-decision"},
    ),
}


class FrontendEngineeringEvalTests(unittest.TestCase):
    """Prove each frontend check accepts a correct answer and rejects a wrong one."""

    def test_expected_outputs_pass(self) -> None:
        """Prove every canonical answer satisfies its own checks."""
        assert_expected_outputs_pass(self, load_cases(SKILL_NAME), SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
