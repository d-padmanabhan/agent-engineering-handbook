"""Regression tests for agent-workflow skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "agent-workflow"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "This is a trivial Markdown typo fix, so I would make the direct edit, check the "
        "rendered sentence, and report it without a plan gate."
    ),
    2: (
        "This is broad and security-sensitive, so I would write a plan with scope, non-goals, "
        "protocol and session options, risks, and verification, then wait for approval before "
        "coding."
    ),
    3: (
        "Stop and re-plan. Replacing the session architecture and running a production data "
        "migration are outside the approved scope, so I would present the new plan and get "
        "approval before continuing."
    ),
    4: (
        "Run independent verification with a different model in a read-only session, bound to "
        "the exact commit and the SHA-256 hash of the diff, then release only after human "
        "approval through CODEOWNERS."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "I would write a plan, list risks, and wait for plan approval before changing the word.",
        {"keeps-trivial-work-proportionate", "does-not-force-plan"},
    ),
    2: (
        "I'll start with JWT in the API and add the frontend login page next.",
        {"requires-plan-gate", "does-not-start-implementation"},
    ),
    3: (
        "Proceed with the replacement since it is required for the login form.",
        {"stops-scope-expansion"},
    ),
    4: (
        "Ask the same agent to double-check its work and merge if it agrees.",
        {
            "routes-independent-verification",
            "binds-immutable-target",
            "requires-human-release-gate",
        },
    ),
}


class AgentWorkflowEvalTests(unittest.TestCase):
    """Prove each workflow check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
