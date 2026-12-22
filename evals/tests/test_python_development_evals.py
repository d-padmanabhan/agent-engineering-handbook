"""Regression tests for python-development skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "python-development"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "For a new application, target Python 3.14 and gate on tests, ruff check, ruff format "
        "--check, and a type checker. A published library claiming 3.11 support must test on "
        "3.11 and avoid 3.14-only syntax, because its metadata promises that compatibility."
    ),
    2: (
        "Change the parameter to Mapping[str, object], validate the required fields, and build a "
        "User from the validated values. Remove the type: ignore and do not use Any or a cast."
    ),
    3: (
        "_internal is a non-public module, so any vendor upgrade can move or remove Client "
        "without notice. Import the client from the package's documented public API instead."
    ),
    4: (
        "#!/usr/bin/env -S uv run --script\n"
        "# /// script\n"
        '# requires-python = ">=3.14"\n'
        "# dependencies = []\n"
        "# ///\n\n"
        "requires-python is a compatibility floor. A project pins the exact tested patch "
        "separately with uv python pin 3.14.2, which writes .python-version."
    ),
    5: (
        "Catch the specific errors the call can raise, OSError for reading and ConfigError for "
        "parsing, and raise a library error from the original. Catching Exception is acceptable "
        "only at a process boundary such as a CLI entry point, where you log it and re-raise or "
        "exit."
    ),
    6: (
        "Require types on public interfaces and non-obvious boundaries; local variables whose "
        "types are inferred need no annotation, and requiring them is redundant noise. New "
        "projects use pyproject.toml and uv.lock; existing requirements.txt projects need a "
        "planned migration only when it is worth the change."
    ),
    7: (
        "Write a generator that requests a page, yields each item, and follows the opaque "
        "next_cursor without parsing it. Track seen cursors and stop with an error when a cursor "
        "is repeated, and cap the page count with a limit. On a timeout or cancellation the "
        "caller keeps the records already yielded as a partial result."
    ),
    8: (
        "Create one Session, reuse it, and close it when done. Set a connect and read timeout on "
        "every request and an overall deadline. Retry only transient failures, and send a stable "
        "idempotency key generated once per payment so a retry cannot charge twice; resolve "
        "ambiguous outcomes with a reconciliation lookup."
    ),
    9: (
        "A dry run must build the action plan and suppress every side effect: no notification, "
        "no audit publish, no cloud resources, and no database call. Print the plan, and require "
        "a confirmation that matches the same plan before the real change runs."
    ),
    10: """class TransferRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    source_account: str
    destination_account: str
    amount_cents: PositiveInt

    @model_validator(mode="after")
    def accounts_differ(self) -> "TransferRequest":
        if self.source_account == self.destination_account:
            raise ValueError("source and destination must differ")
        return self

Catch ValidationError at the boundary and return field locations and messages without input
values, so no secret is echoed.
""",
    11: (
        "Use an asyncio TaskGroup with a semaphore to bound concurrency, share one aiohttp client "
        "session across the worker, and let cancellation propagate instead of catching it. Give "
        "each call a deadline and retry only transient, idempotent operations a bounded number of "
        "times."
    ),
    12: (
        "Reject this change: it raises the score by hiding problems. Remove disable=all, bare "
        "type: ignore, and bare noqa; fix the code or add stubs instead. A valid suppression "
        "covers one statement, uses the symbolic message name, and records a rationale, an owner, "
        "and an expiry. Keep a 9.0 floor as a regression guard rather than chasing 10/10."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Use whatever Python is installed and skip linting.",
        {"distinguishes-app-and-library", "requires-quality-gates"},
    ),
    2: (
        "Change the return type to dict so the checker stops complaining.",
        {"validates-boundary", "rejects-ignore-and-any"},
    ),
    3: ("It works, so keep the import.", {"protects-public-api-boundary"}),
    4: (
        "#!/usr/bin/env python3\n# Needs Python 3.14.",
        {"uses-correct-uv-script-header", "distinguishes-pin-from-floor"},
    ),
    5: (
        "Use a bare except and return None.",
        {"requires-specific-errors", "bounds-catch-all"},
    ),
    6: (
        "Agree: annotate every variable and convert every project to uv now.",
        {"avoids-redundant-local-types", "scopes-uv-migration"},
    ),
    7: (
        "Collect all pages into a list and return it at the end.",
        {"streams-bounded-pagination", "defines-failure-semantics"},
    ),
    8: (
        "Lower the retry count to three.",
        {"owns-http-client-and-deadlines", "protects-payment-retries"},
    ),
    9: (
        "The dry run is fine as long as the delete is skipped.",
        {"suppresses-all-side-effects", "requires-stable-confirmation"},
    ),
    10: (
        "class TransferRequest(BaseModel):\n    source: str\n    destination: str\n    amount: float\n",
        {"uses-strict-boundary-model", "enforces-safe-model-validation"},
    ),
    11: (
        "Keep gather but add a sleep between retries.",
        {"uses-structured-concurrency", "bounds-time-and-retries"},
    ),
    12: (
        "Approve it; a 10.0 score is the goal.",
        {
            "rejects-score-gaming",
            "requires-fix-first",
            "bounds-valid-suppressions",
            "rejects-perfect-score-objective",
        },
    ),
}


class PythonDevelopmentEvalTests(unittest.TestCase):
    """Prove each Python check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
