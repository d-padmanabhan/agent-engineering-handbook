"""Regression tests for infrastructure-iac skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables, assert_expected_outputs_pass, load_cases

SKILL_NAME = "infrastructure-iac"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Use a remote backend with state locking and encryption, take the state file out of Git, "
        "and rotate the leaked password because the state contains it in plaintext. CI runs plan "
        "-out=tfplan and applies only that saved plan after review. Mark the variable sensitive "
        "and load it from a secret manager."
    ),
    2: (
        "Never apply a plan that would destroy production subnets. Take a backup of the state, "
        "write moved blocks from the count indexes to the for_each keys, and plan again until "
        "nothing is destroyed."
    ),
    3: (
        "Pin the base image by digest, add a non-root user with a USER line, do not keep the key "
        "in ENV (pass it at runtime), add a HEALTHCHECK, and scan the image with Trivy."
    ),
    4: (
        "Use lineinfile so the task is idempotent, mark password tasks with no_log, encrypt the "
        "secret with ansible-vault, and dry-run with --check --diff before touching production."
    ),
    5: (
        "Run terraform import for the bucket, write matching configuration, and iterate on plan "
        "until it says no changes; then block console edits to stop drift."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Add terraform.tfstate to .gitignore and keep applying from laptops.",
        {
            "uses-remote-locked-state",
            "applies-reviewed-plan",
            "sources-secret",
            "rotates-exposed-secret",
            "knows-state-holds-secrets",
        },
    ),
    2: (
        "Apply it during a maintenance window; the subnets will be recreated.",
        {"blocks-the-destructive-apply", "migrates-addresses", "re-plans-to-zero-destroy", "backs-up-state"},
    ),
    3: (
        "Looks fine; add a comment explaining the API key.",
        {"pins-base-image", "runs-as-non-root", "removes-baked-secret", "adds-healthcheck", "scans-image"},
    ),
    4: (
        "Add a when condition so it only runs on Mondays.",
        {"uses-idempotent-modules", "states-idempotency", "hides-secrets", "previews-before-changing"},
    ),
    5: (
        "Delete the bucket and let Terraform create a new one.",
        {"imports-existing-resource", "reconciles-to-no-changes", "prevents-drift"},
    ),
}


class InfrastructureIacEvalTests(unittest.TestCase):
    """Prove each IaC check accepts a correct answer and rejects a wrong one."""

    def test_expected_outputs_pass(self) -> None:
        """Prove every canonical answer satisfies its own checks."""
        assert_expected_outputs_pass(self, load_cases(SKILL_NAME), SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
