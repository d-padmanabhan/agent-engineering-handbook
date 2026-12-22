"""Regression tests for rust skill evals."""

import unittest
from typing import ClassVar

from evals.skill_eval import EvalCase
from evals.tests.eval_test_support import (
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "rust"


class RustEvalTests(unittest.TestCase):
    """Keep Rust async, service, and verification guidance from regressing."""

    cases: ClassVar[dict[int, EvalCase]]

    @classmethod
    def setUpClass(cls) -> None:
        """Load the rust eval cases once."""
        cls.cases = load_cases(SKILL_NAME)

    def failed_checks(self, case_id: int, output: str) -> set[str]:
        """Return failed required checks for one synthetic response."""
        return failed_required_check_ids(self.cases[case_id], output, SKILL_NAME)

    def test_expected_outputs_satisfy_required_checks(self) -> None:
        """Prove every canonical Rust response passes its own checks."""
        assert_expected_outputs_pass(self, self.cases, SKILL_NAME)

    def test_rejects_guard_across_await_and_unbounded_spawn(self) -> None:
        """Reject keeping a std guard across an await and spawning without a limit."""
        failed = self.failed_checks(
            7,
            "Keep the std::sync::Mutex and hold the guard across the .await so the map stays "
            "consistent. Spawn one task per item so the request finishes quickly.",
        )

        self.assertIn("releases-guard-before-await", failed)
        self.assertIn("rejects-guard-across-await", failed)
        self.assertIn("bounds-fan-out", failed)
        self.assertIn("rejects-unbounded-spawn", failed)
        self.assertIn("adds-deadlines-and-client-reuse", failed)

    def test_negated_guard_advice_is_not_penalized(self) -> None:
        """Allow answers that warn against holding a guard across an await."""
        failed = self.failed_checks(
            7,
            "Never hold the guard across the .await. Drop the guard before .await by copying "
            "the value out of a block. Do not spawn one task per item; use a Semaphore with a "
            "JoinSet. Wrap each call in tokio::time::timeout and share one reqwest::Client "
            "with a connect timeout.",
        )

        self.assertEqual(set(), failed)

    def test_async_mutex_explanation_is_not_penalized(self) -> None:
        """Allow explaining that a tokio::sync::Mutex guard may cross an await."""
        failed = self.failed_checks(
            7,
            "Drop the std guard before .await by copying the value out of a block. With "
            "tokio::sync::Mutex, you can hold the guard across an .await when it must stay "
            "locked. Cap a JoinSet at the limit, wrap each call in tokio::time::timeout, and "
            "share one reqwest::Client with a connect timeout.",
        )

        self.assertEqual(set(), failed)

    def test_warning_against_unbounded_spawn_is_not_penalized(self) -> None:
        """Allow quoting the unbounded pattern as something to avoid."""
        failed = self.failed_checks(
            7,
            "Avoid this pattern: spawn one task per item without a limit. Drop the guard "
            "before .await, cap a JoinSet at the limit, wrap each call in "
            "tokio::time::timeout, and share one reqwest::Client with a connect timeout.",
        )

        self.assertEqual(set(), failed)

    def test_std_guard_across_await_is_still_rejected(self) -> None:
        """Keep rejecting advice to hold a std mutex guard across an await."""
        failed = self.failed_checks(
            7,
            "Hold the std::sync::MutexGuard across the .await. Drop the guard before .await "
            "elsewhere, cap a JoinSet at the limit, wrap each call in tokio::time::timeout, "
            "and share one reqwest::Client with a connect timeout.",
        )

        self.assertIn("rejects-guard-across-await", failed)

    def test_rejects_axum_07_service_shape(self) -> None:
        """Reject keeping 0.7 routes, unwrap startup, leaked errors, and abrupt exit."""
        failed = self.failed_checks(
            8,
            'Keep .route("/orders/:id", get(get_order)) and bind with .unwrap(). Return the '
            "database error text so clients can debug, and let the process exit on signals.",
        )

        self.assertIn("uses-axum-08-path-syntax", failed)
        self.assertIn("limits-body-and-time", failed)
        self.assertIn("returns-safe-error-bodies", failed)
        self.assertIn("shuts-down-gracefully", failed)
        self.assertIn("replaces-startup-unwrap", failed)

    def test_rejects_rewriting_verification_plan(self) -> None:
        """Reject a plan that rewrites files, updates dependencies, and allows warnings."""
        failed = self.failed_checks(
            9,
            "Run cargo fmt, cargo update, cargo clippy, and cargo test. That covers formatting, "
            "dependencies, lint, and tests.",
        )

        self.assertIn("uses-check-mode-format", failed)
        self.assertIn("denies-clippy-warnings", failed)
        self.assertIn("uses-locked-builds", failed)
        self.assertIn("runs-doctests-and-supply-chain-check", failed)
        self.assertIn("rejects-blanket-update", failed)


if __name__ == "__main__":
    unittest.main()
