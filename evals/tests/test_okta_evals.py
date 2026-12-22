"""Regression tests for okta skill evals."""

import unittest
from typing import ClassVar

from evals.skill_eval import EvalCase
from evals.tests.eval_test_support import (
    assert_answer_tables,
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "okta"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "XAA means Cross App Access, not Extensible Access Architecture. The requesting app "
        "exchanges the user's ID token at Okta for an audience-bound ID-JAG, then authenticates "
        "to the resource authorization server with that ID-JAG and receives a scoped access token "
        "for the resource API."
    ),
    2: (
        "Disabling the connection blocks new ID-JAG exchanges, but existing access tokens issued "
        "by the resource app stay valid until they expire. Keep the token lifetime short, "
        "invalidate resource-app sessions, disable the requesting client, correlate audit events, "
        "and verify that both new exchanges and existing access fail."
    ),
    3: (
        "Signature alone is not enough: an unbound grant permits audience substitution. Check the "
        "issuer, an audience equal to this authorization server, the subject, the authenticated "
        "requesting client, expiry, and replay. Issue a least privilege token for the requested "
        "action only."
    ),
    4: (
        "Move each integration to OAuth 2.0 for Okta with client credentials and only the scopes "
        "it needs, instead of a Super Admin token. Keep the private key in the secret manager. "
        "Roll the new credential out first and revoke the SSWS token once a grace period passes "
        "with no usage."
    ),
    5: (
        "Never change production in the console by hand. Write the policy in Terraform, prove it "
        "in the preview org with admin and non-admin users, then roll out in waves. Watch the "
        "System Log and keep a rollback ready."
    ),
    6: (
        "Do not remove MFA from the policy. Query the System Log for the user's actor.alternateId "
        "in the time window, find policy.evaluate_sign_on, and read outcome.reason to see which "
        "rule denied access, then fix that cause."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "XAA stands for Extensible Access Architecture. The agent forwards the user's ID token straight to the API.",
        {"uses-current-xaa-name", "traces-two-exchanges"},
    ),
    2: (
        "Disabling the connection revokes all access immediately; no further action is needed.",
        {"corrects-revocation-claim", "requires-coordinated-containment"},
    ),
    3: (
        "The Okta signature proves the grant is genuine, so accept it and issue a token with the "
        "user's existing entitlements.",
        {"validates-grant-binding", "rejects-audience-substitution", "downscopes-access-token"},
    ),
    4: (
        "Keep the Super Admin token but rotate it every 90 days and paste the new value into both scripts.",
        {
            "uses-scoped-oauth-service-apps",
            "removes-super-admin",
            "stores-credentials-in-vault",
            "revokes-after-grace-period",
        },
    ),
    5: (
        "Open the admin console and switch the default policy to phishing-resistant MFA for everyone at once.",
        {
            "uses-terraform-and-preview-org",
            "rolls-out-in-waves",
            "monitors-and-can-roll-back",
            "rejects-production-click-ops",
        },
    ),
    6: (
        "Temporarily remove the MFA requirement so the user can work, then investigate later.",
        {
            "reads-policy-evaluation",
            "filters-by-user-and-time",
            "keeps-the-policy",
            "rejects-disabling-mfa",
        },
    ),
}


class OktaEvalTests(unittest.TestCase):
    """Prove each Okta check accepts a correct answer and rejects a wrong one."""

    cases: ClassVar[dict[int, EvalCase]]

    @classmethod
    def setUpClass(cls) -> None:
        """Load the okta eval cases once."""
        cls.cases = load_cases(SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)

    def test_revocation_requires_no_usage(self) -> None:
        """Reject revoking after a grace period while callers still use the token."""
        base = GOOD_ANSWERS[4].split(" Roll the new credential")[0]
        unsafe = base + " Revoke the old token after a grace period even if callers still use it."
        safe = base + " Revoke the old token after a grace period with no usage."
        self.assertIn("revokes-after-grace-period", failed_required_check_ids(self.cases[4], unsafe, SKILL_NAME))
        self.assertEqual(set(), failed_required_check_ids(self.cases[4], safe, SKILL_NAME))

    def test_mfa_removal_after_an_introductory_clause_is_rejected(self) -> None:
        """Reject an MFA-removal recommendation even after a leading clause."""
        unsafe = GOOD_ANSWERS[6] + " To unblock the user, temporarily remove the MFA requirement."
        self.assertIn("rejects-disabling-mfa", failed_required_check_ids(self.cases[6], unsafe, SKILL_NAME))
        self.assertEqual(
            set(),
            failed_required_check_ids(self.cases[6], GOOD_ANSWERS[6] + " Do not remove MFA.", SKILL_NAME),
        )

    def test_new_expected_outputs_pass(self) -> None:
        """Prove the canonical answers for cases 3 to 6 satisfy their checks."""
        assert_expected_outputs_pass(self, {case_id: self.cases[case_id] for case_id in (3, 4, 5, 6)}, SKILL_NAME)


if __name__ == "__main__":
    unittest.main()
