"""Regression tests for golang skill evals."""

import unittest
from typing import ClassVar

from evals.skill_eval import EvalCase
from evals.tests.eval_test_support import (
    assert_answer_tables,
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "golang"

GOOD_ANSWERS: dict[int, str] = {
    1: """// Package client fetches documents from the ACME API.
package client

// Client fetches documents over a pooled connection. It is safe for concurrent use
// by multiple goroutines. Callers must call Close when finished.
type Client struct {
	pool *pool
}

// NewClient returns a Client for baseURL. The caller owns the returned Client and
// must close it.
func NewClient(baseURL string) (*Client, error)

// Fetch returns the document with the given id. It stops and returns ctx.Err() when
// the context is cancelled, and returns ErrNotFound when the document does not exist.
func (c *Client) Fetch(ctx context.Context, id string) (Document, error)

// Close releases the connection pool. Fetch calls after Close return ErrClosed.
func (c *Client) Close() error
""",
    2: (
        "Add doc comments that begin with the exported identifier: // Worker processes queued "
        "jobs and is safe for concurrent use, and // Start launches the worker and returns an "
        "error if it is already running. Remove the normalize comment; it restates the name, and "
        "obvious unexported helpers need no comment."
    ),
    6: (
        "Keep the deterministic gates: gofmt, go vet, golangci-lint, go test -race, and "
        "govulncheck, plus coverage evidence. Set max-issues-per-linter: 0 and max-same-issues: 0 "
        "so reporting is complete. Do not replace these checks with a score, and do not add "
        "suppressions to raise one. The Go Report Card is retired, and gocode-score and codescore "
        "are advisory at most. Use CRAP analysis, which combines complexity and coverage, only to "
        "find hotspot functions; it is not proof of quality."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "type Client struct{}\n"
        "func NewClient() *Client { return &Client{} }\n"
        'func (c *Client) Fetch(id string) string { return "" }\n',
        {"documents-package-and-exports", "documents-semantic-contract"},
    ),
    2: (
        "Add a comment to normalize explaining every parameter, and leave Worker and Start as they are.",
        {"requires-exported-comments", "rejects-redundant-private-comment", "requires-useful-contract"},
    ),
    6: (
        "Require gocode-score >= 90 and an A+ Go Report Card grade. "
        "Those two scores replace lint, tests, coverage, and security checks.",
        {
            "retains-deterministic-go-gates",
            "requires-complete-lint-reporting",
            "rejects-score-as-quality-gate",
            "classifies-retired-and-experimental-tools",
            "limits-crap-to-hotspot-analysis",
        },
    ),
}


class GolangEvalTests(unittest.TestCase):
    """Prove each Go check accepts a correct answer and rejects a wrong one."""

    cases: ClassVar[dict[int, EvalCase]]

    @classmethod
    def setUpClass(cls) -> None:
        """Load the golang eval cases once."""
        cls.cases = load_cases(SKILL_NAME)

    def failed_checks(self, case_id: int, output: str) -> set[str]:
        """Return failed required checks for one synthetic response."""
        return failed_required_check_ids(self.cases[case_id], output, SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)

    def test_quality_gate_expected_output_satisfies_required_checks(self) -> None:
        """Prove the canonical Go quality-gate response passes."""
        assert_expected_outputs_pass(
            self,
            {6: self.cases[6]},
            SKILL_NAME,
        )

    def test_rejects_single_score_as_go_quality_gate(self) -> None:
        """Reject replacing deterministic checks with one composite score."""
        failed = self.failed_checks(
            6,
            "Require gocode-score >= 90 and an A+ Go Report Card grade. "
            "Those two scores replace lint, tests, coverage, and security checks.",
        )

        self.assertIn("retains-deterministic-go-gates", failed)
        self.assertIn("requires-complete-lint-reporting", failed)
        self.assertIn("rejects-score-as-quality-gate", failed)
        self.assertIn("classifies-retired-and-experimental-tools", failed)
        self.assertIn("limits-crap-to-hotspot-analysis", failed)


if __name__ == "__main__":
    unittest.main()
