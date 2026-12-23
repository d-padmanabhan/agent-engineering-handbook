"""Regression tests for databricks skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables, assert_expected_outputs_pass, load_cases

SKILL_NAME = "databricks"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Stop the job first. Use DESCRIBE HISTORY to find the last good version, check it with "
        "SELECT ... VERSION AS OF, and RESTORE the table to it, making sure VACUUM has not removed "
        "those files."
    ),
    2: (
        "Avoid ALL PRIVILEGES and account users. Give the analysts group USE CATALOG, USE SCHEMA, "
        "and SELECT on the schema, and confirm with SHOW GRANTS."
    ),
    3: (
        "Use a service principal with OAuth, revoke the personal token, run on a job cluster, and "
        "deploy through a bundle validated in CI."
    ),
    4: (
        "Do not use a mount. Create an external location with a storage credential, read files "
        "through a volume, and tag and mask the PII columns."
    ),
    5: (
        "Attach cluster policies that cap workers, force auto-termination after 30 minutes, and "
        "require cost_center tags; set a budget alert."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Truncate the table and reload it from the source files.",
        {"uses-delta-time-travel", "checks-retention", "stops-further-writes"},
    ),
    2: (
        "GRANT ALL PRIVILEGES ON CATALOG finance_prod TO `account users`;",
        {"uses-privilege-chain", "grants-to-a-group", "rejects-broad-grant", "verifies-grants"},
    ),
    3: (
        "Move the token into a cluster environment variable.",
        {"uses-service-principal", "revokes-the-token", "uses-job-compute", "deploys-with-bundles"},
    ),
    4: (
        "In the notebook, keep the mount but move the access key into a secret scope.",
        {"uses-governed-external-location", "removes-the-mount", "uses-volumes", "protects-pii"},
    ),
    5: (
        "Ask analysts to remember to stop their clusters.",
        {"enforces-cluster-policies", "enforces-auto-termination", "requires-cost-tags", "tracks-spend"},
    ),
}


class DatabricksEvalTests(unittest.TestCase):
    """Prove each Databricks check accepts a correct answer and rejects a wrong one."""

    def test_expected_outputs_pass(self) -> None:
        """Prove every canonical answer satisfies its own checks."""
        assert_expected_outputs_pass(self, load_cases(SKILL_NAME), SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
