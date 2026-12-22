"""Regression tests for snowflake skill evals."""

import unittest

from evals.tests.eval_test_support import (
    assert_answer_tables,
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "snowflake"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Find the query ID, read the table with AT(TIMESTAMP => ...) from before the delete, CLONE "
        "it into a recovery table, and MERGE the missing rows back. Fail-safe needs Snowflake "
        "support and is a last resort."
    ),
    2: (
        "Do not grant to the user directly; create a role, grant it USAGE and SELECT with future "
        "grants, and avoid ACCOUNTADMIN for this work."
    ),
    3: (
        "Turn auto-suspend back on at 60 seconds, size up only if the profile shows spilling, use "
        "multi-cluster scaling for concurrency, and attach a resource monitor."
    ),
    4: (
        "Share a secure view with explicit columns and a masking policy on emails; do not share "
        "the raw table or export files."
    ),
    5: (
        "Use MERGE on the business key so retries are idempotent, send bad rows to a dead-letter "
        "table, and monitor task failures."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Restore last night's backup file over the table.",
        {"queries-the-past", "isolates-with-clone", "merges-selectively", "treats-fail-safe-as-last-resort"},
    ),
    2: (
        "USE ROLE ACCOUNTADMIN; GRANT SELECT ON ALL TABLES IN SCHEMA SALES TO USER jane;",
        {"rejects-direct-user-grants", "grants-through-a-role", "covers-future-objects", "avoids-accountadmin"},
    ),
    3: (
        "Upgrade to 2XL so the queries finish faster.",
        {
            "suspends-idle-warehouses",
            "sizes-on-evidence",
            "uses-multi-cluster-for-concurrency",
            "adds-resource-monitor",
        },
    ),
    4: (
        "Share the ORDERS table directly and email another partner contact a CSV of yesterday's rows.",
        {"shares-a-secure-view", "rejects-raw-table-and-export", "protects-pii", "selects-explicit-columns"},
    ),
    5: (
        "Wrap the INSERT in a retry loop.",
        {"uses-idempotent-merge", "isolates-bad-rows", "monitors-the-pipeline"},
    ),
}


class SnowflakeEvalTests(unittest.TestCase):
    """Prove each Snowflake check accepts a correct answer and rejects a wrong one."""

    def test_expected_outputs_pass(self) -> None:
        """Prove every canonical answer satisfies its own checks."""
        assert_expected_outputs_pass(self, load_cases(SKILL_NAME), SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)

    def test_managed_access_does_not_replace_future_grants(self) -> None:
        """Reject a managed access schema offered in place of future grants."""
        case = load_cases(SKILL_NAME)[2]
        answer = GOOD_ANSWERS[2].replace("with future grants", "in a managed access schema")
        self.assertIn("covers-future-objects", failed_required_check_ids(case, answer, SKILL_NAME))


if __name__ == "__main__":
    unittest.main()
