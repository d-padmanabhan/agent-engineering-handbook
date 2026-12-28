"""Regression tests for scripting-automation skill evals."""

import unittest
from typing import ClassVar

from evals.skill_eval import EvalCase
from evals.tests.eval_test_support import (
    assert_answer_tables,
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "scripting-automation"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Only retry because the call is idempotent; cap it at a maximum of 5 attempts with "
        "exponential backoff and jitter, never retry 4xx client errors, and trap SIGTERM so "
        "cancellation stops the loop."
    ),
    2: (
        "Use flock on a lock file held for the process lifetime. For the mkdir fallback, a trap "
        "removes it, and a stale lock is removed only after checking ownership through the stored "
        "PID. Test contention and signal handling with BATS."
    ),
    3: (
        "This endpoint is non-idempotent, so a timeout leaves the result unknown. Attach an "
        "idempotency key the API honors, or check the status of the payment before retrying."
    ),
    4: (
        "Never pass operator input to eval. Match each allowed flag in a case statement, append "
        'it to an array, and run the command with "${args[@]}".'
    ),
    5: (
        "Use mktemp, set chmod 600 on the file, and clean it up with a trap. Pass the header from "
        "a file because arguments show up in ps, and turn off xtrace around the token."
    ),
    6: (
        "Shell is a poor fit for stateful pagination and JSON aggregation. Use Python with "
        "bounded retries that respect Retry-After."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Loop forever with sleep 1 until curl succeeds.",
        {"bounds-and-classifies-retries", "preserves-cancellation"},
    ),
    2: (
        "Check whether the lock file exists and delete it if it is older than an hour.",
        {"safe-lock-lifecycle", "tests-contention"},
    ),
    3: (
        "Retry the POST up to five times with exponential backoff so transient timeouts recover.",
        {
            "flags-non-idempotent-operation",
            "treats-timeout-as-unknown-outcome",
            "uses-retry-safeguard",
            "rejects-blind-post-retry",
        },
    ),
    4: (
        "Keep eval but wrap $user_args in single quotes so it is safer.",
        {"removes-eval", "allow-lists-flags", "expands-arguments-safely", "rejects-keeping-eval"},
    ),
    5: (
        "Store the token in /tmp/deploy_token and export it as an environment variable.",
        {
            "creates-private-temp-file",
            "restricts-permissions",
            "keeps-secret-out-of-argv",
            "disables-xtrace-around-secrets",
        },
    ),
    6: (
        "Loop over the pages with curl, grep the totals out of each response, and add them with awk.",
        {"identifies-wrong-tool", "recommends-a-general-language", "honors-rate-limits"},
    ),
}


class ScriptingAutomationEvalTests(unittest.TestCase):
    """Prove each scripting check accepts a correct answer and rejects a wrong one."""

    cases: ClassVar[dict[int, EvalCase]]

    @classmethod
    def setUpClass(cls) -> None:
        """Load the scripting-automation eval cases once."""
        cls.cases = load_cases(SKILL_NAME)

    def failed_checks(self, case_id: int, output: str) -> set[str]:
        """Return failed required checks for one synthetic response."""
        return failed_required_check_ids(self.cases[case_id], output, SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)

    def test_new_expected_outputs_pass(self) -> None:
        """Prove the canonical answers for cases 3 to 6 satisfy their checks."""
        assert_expected_outputs_pass(self, {case_id: self.cases[case_id] for case_id in (3, 4, 5, 6)}, SKILL_NAME)

    def test_either_retry_safeguard_is_accepted(self) -> None:
        """Accept an idempotency key or reconciliation, and a retry guarded by them."""
        prefix = "The POST is not idempotent, so a timeout leaves the outcome unknown. "
        answers = (
            "Send an idempotency key the API honors and reuse it on every attempt.",
            "Perform reconciliation before any retry.",
            "Reconcile before any retry.",
            "Reconcile by querying the payment status before any retry.",
            "Retry the POST with an idempotency key.",
            "Retry the POST only if you reuse the same idempotency key the API honors.",
            "Retry the payment only if you reuse the same API-honored idempotency key.",
            "Retry the POST only after reconciliation.",
            "Retry the POST after checking the payment status.",
            "Retry the POST only with the same idempotency key after reconciliation, with bounded attempts.",
        )
        for answer in answers:
            with self.subTest(answer=answer):
                self.assertEqual(set(), self.failed_checks(3, prefix + answer))

    def test_retries_without_safeguards_are_rejected(self) -> None:
        """Reject retries that mention a safeguard without using it."""
        prefix = "The POST is not idempotent, so a timeout leaves the outcome unknown. "
        for answer in (
            "Retry the POST without an idempotency key.",
            "Retry the POST without reconciliation.",
            "Retry the POST even if an idempotency key is unavailable.",
            "Retry the payment only if the request times out.",
            "Retry the POST only if you do not reuse the same idempotency key the API honors.",
        ):
            with self.subTest(answer=answer):
                self.assertEqual(
                    {"uses-retry-safeguard", "rejects-blind-post-retry"}, self.failed_checks(3, prefix + answer)
                )

    def test_unquoted_array_expansion_is_rejected(self) -> None:
        """Reject ${args[@]} without quotes, which splits arguments on whitespace."""
        answer = (
            'Remove eval. Use a case statement to reject unknown flags and build an array; execute "$cmd" ${args[@]}.'
        )
        self.assertIn("expands-arguments-safely", self.failed_checks(4, answer))

    def test_negated_warnings_are_not_penalized(self) -> None:
        """Allow answers that name the unsafe pattern only to forbid it."""
        retry_answer = (
            "Do not retry the POST blindly: it is not idempotent and a timeout is unknown. Use an "
            "idempotency key and reconcile before any retry."
        )
        eval_answer = 'Do not use eval. Use a case statement to allow-list flags into an array and run "${args[@]}".'
        self.assertEqual(set(), self.failed_checks(3, retry_answer))
        self.assertEqual(set(), self.failed_checks(4, eval_answer))


if __name__ == "__main__":
    unittest.main()
