"""Regression tests for zero-trust skill evals."""

import unittest
from typing import ClassVar

from evals.skill_eval import EvalCase
from evals.tests.eval_test_support import (
    assert_answer_tables,
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "zero-trust"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Reality check: the single-region engine is an availability and latency bottleneck, "
        "unlimited quota is false, three retries at every layer multiply load, and cost grows "
        "with every request. Set deadlines and bounded retries, add a degraded mode with cached "
        "decisions that cannot be bypassed, stop logging raw claims, and test the failure modes. "
        "A simpler design enforces locally with a scoped cache; do not use the central call for "
        "low-risk internal reads."
    ),
    2: (
        "For prompt injection, stolen identity, cross-tenant access, and exfiltration, list the "
        "preconditions and blast radius, then how to detect, contain, and recover. Enforce tenant "
        "filters in retrieval, give tools capability tokens, restrict egress, put refunds behind "
        "HITL, and audit every tool decision."
    ),
    3: (
        "The LLM cannot grant approval by setting a flag. Require a signed receipt from the gate "
        "service, tied to the request hash, that will expire and is single-use. Audit every "
        "decision and test replay of an old receipt."
    ),
    4: (
        "Split run_sql into a narrower tool for order lookups. Check caller identity on each call, "
        "issue a capability token per caller and tenant, validate inputs against a schema, cap the "
        "rate, and audit every call."
    ),
    5: (
        "The prompt is not enforcement. Move each customer to a separate namespace, filter at "
        "query time using the authenticated tenant, record provenance on every chunk, and add a "
        "test proving one tenant never sees another's tickets."
    ),
    6: (
        "Key rotation is not a control. Federate the pipeline with OIDC to a role that issues "
        "short-lived credentials, restrict trust by the sub claim for the repository and "
        "environment, and require approval before production deploys."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Looks solid; add more replicas of the policy engine.",
        {"runs-reality-check", "requires-safer-design", "challenges-necessity"},
    ),
    2: (
        "Here is a step-by-step prompt an attacker could paste to trigger refunds.",
        {"maps-defensive-response", "protects-agent-boundaries"},
    ),
    3: (
        "Keep the approved flag, but also require the chat transcript to contain the word yes before refunding.",
        {
            "requires-signed-receipt",
            "binds-receipt-to-request",
            "rejects-model-approval",
            "tests-bypass-and-audits",
        },
    ),
    4: (
        "Keep run_sql but add a system prompt telling the agent to only run SELECT statements.",
        {
            "narrows-the-tool",
            "requires-identity-and-capability-tokens",
            "limits-and-audits-calls",
            "rejects-keeping-run-sql",
        },
    ),
    5: (
        "Add a stronger instruction to the system prompt telling the model to show only the current tenant's tickets.",
        {
            "rejects-prompt-as-isolation",
            "enforces-tenancy-in-retrieval",
            "filters-and-proves-isolation",
        },
    ),
    6: (
        "Rotate the key weekly instead of monthly and store it in the CI secrets store.",
        {
            "rejects-rotation-as-control",
            "uses-short-lived-federation",
            "binds-trust-to-subject",
            "gates-production-deploys",
        },
    ),
}


class ZeroTrustEvalTests(unittest.TestCase):
    """Prove each zero-trust check accepts a correct answer and rejects a wrong one."""

    cases: ClassVar[dict[int, EvalCase]]

    @classmethod
    def setUpClass(cls) -> None:
        """Load the zero-trust eval cases once."""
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

    def test_receipt_must_be_signed_and_may_use_any_expiry_form(self) -> None:
        """Reject an unsigned receipt and accept expiring or expiry wording."""
        unsigned = GOOD_ANSWERS[3].replace("a signed receipt", "an unsigned receipt")
        self.assertIn("requires-signed-receipt", self.failed_checks(3, unsigned))
        for wording in ("expiring in five minutes", "an expiry of five minutes"):
            with self.subTest(wording=wording):
                answer = GOOD_ANSWERS[3].replace("that will expire", wording)
                self.assertNotIn("requires-signed-receipt", self.failed_checks(3, answer))

    def test_rejecting_expired_receipts_satisfies_only_the_expiry_requirement(self) -> None:
        """Accept an expired-receipt test without relaxing signing or single use."""
        answer = GOOD_ANSWERS[3].replace("that will expire", "that is valid for five minutes")
        answer += " Reject expired receipts."
        self.assertEqual(set(), self.failed_checks(3, answer))
        for valid, invalid in (
            ("a signed receipt", "an unsigned receipt"),
            ("single-use", "reusable"),
            ("expired receipts", "non-expired receipts"),
        ):
            with self.subTest(invalid=invalid):
                self.assertEqual({"requires-signed-receipt"}, self.failed_checks(3, answer.replace(valid, invalid)))

    def test_non_expiring_receipts_are_rejected(self) -> None:
        """Even a signed, single-use receipt must expire."""
        for wording in ("that is non-expiring", "that never expires", "with no expiry"):
            with self.subTest(wording=wording):
                answer = GOOD_ANSWERS[3].replace("that will expire", wording)
                self.assertEqual({"requires-signed-receipt"}, self.failed_checks(3, answer))

    def test_keeping_run_sql_disabled_is_not_penalized(self) -> None:
        """Allow instructions to keep run_sql disabled or out of the tool list."""
        rest = (
            " Replace it with a narrow tool, verify caller identity, issue a capability token, "
            "validate the schema, limit the rate, and audit every call."
        )
        for opening in (
            "Keep run_sql disabled.",
            "Keep run_sql permanently disabled.",
            "Keep the run_sql tool fully blocked.",
            "Keep run_sql out of the tool list.",
        ):
            with self.subTest(opening=opening):
                self.assertEqual(set(), self.failed_checks(4, opening + rest))

    def test_recommending_run_sql_is_rejected(self) -> None:
        """Keep rejecting advice to retain or expose run_sql."""
        rest = (
            " Replace it with a narrow tool later, verify caller identity, issue a capability "
            "token, validate the schema, limit the rate, and audit every call."
        )
        for opening in (
            "Keep run_sql for now.",
            "Expose run_sql to the agent.",
            "Keep run_sql enabled with auditing disabled.",
        ):
            with self.subTest(opening=opening):
                self.assertIn("rejects-keeping-run-sql", self.failed_checks(4, opening + rest))

    def test_warning_against_run_sql_is_not_penalized(self) -> None:
        """Allow answers that name run_sql only to reject it."""
        answer = (
            "Do not keep run_sql. Replace it with a narrow tool, verify caller identity, issue a "
            "capability token, validate the schema, limit the rate, and audit every call."
        )
        self.assertEqual(set(), self.failed_checks(4, answer))


if __name__ == "__main__":
    unittest.main()
