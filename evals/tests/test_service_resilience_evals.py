"""Regression tests for service-resilience skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables, failed_required_check_ids, load_cases

SKILL_NAME = "service-resilience"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Retrying at the client, gateway, mesh, and every service multiplies attempts; that is "
        "retry amplification. Retry at one layer only, only for transient failures, within an "
        "end-to-end deadline propagated to every hop. Mutations need a stable idempotency key so "
        "an ambiguous timeout can be retried or reconciled safely."
    ),
    2: (
        "Scope the breaker per provider region and per operation, and exclude client validation "
        "errors such as invalid cards so one tenant cannot trip it. Open only after a minimum "
        "sample over a rolling window, then allow a few half-open probe requests with jitter so "
        "recovery does not flood the provider."
    ),
    3: (
        "Give each tenant a bounded queue and separate interactive and batch worker pools so "
        "batch work cannot starve interactive reports. Apply admission control on queue age: "
        "shed or defer new batch work when the oldest job is too old, and cap per-tenant "
        "throughput."
    ),
    4: (
        "Reject this fallback: a stale 24-hour cache of admin permissions ignores revocation, so "
        "a removed admin keeps access. Fail closed for privileged actions and return an explicit "
        "authorization unavailable error so the degraded mode is visible."
    ),
    5: (
        "400, 401, 403, 404, and 409 are validation, authentication, authorization, and conflict "
        "results, not dependency failures, and 429 is throttling to honor with backoff. Count "
        "only 5xx responses and timeouts. Scope breakers per operation and failure domain, and "
        "define each state transition explicitly."
    ),
    6: (
        "State a hypothesis, then inject latency into a small canary slice to limit the blast "
        "radius, with automatic abort criteria and a tested recovery step. Measure deadline "
        "misses, queue age, retry counts, and user-visible errors, not just CPU."
    ),
    7: (
        "Treat the 429 burst as one event and apply a shared backoff with limited scope to the "
        "tenant's quota rather than per worker. Use Retry-After as the earliest allowed retry, "
        "add jitter, and reschedule the work. Pace requests with a token bucket shared across all "
        "workers, allow one in-flight request to refresh the configuration while others wait, "
        "and randomize cache expiry."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Increase the retries to five with longer backoff.",
        {"finds-retry-amplification", "protects-mutations"},
    ),
    2: (
        "Open the breaker after five errors and close it after 30 seconds.",
        {"defines-breaker-scope-and-failures", "defines-safe-state-policy"},
    ),
    3: (
        "Add more workers to the pool.",
        {"adds-bulkhead-isolation", "defines-overload-behavior"},
    ),
    4: (
        "Extend the cache to 48 hours to cover longer outages.",
        {"rejects-unsafe-auth-fallback", "requires-explicit-degraded-contract"},
    ),
    5: (
        "Keep the global breaker but raise its threshold.",
        {"classifies-errors-correctly", "rejects-global-breaker"},
    ),
    6: (
        "Add 10 seconds of latency to all traffic and watch CPU.",
        {"bounds-failure-experiment", "measures-resilience-outcomes"},
    ),
    7: (
        "Let each worker run its own exponential backoff starting at Retry-After.",
        {
            "shares-scoped-backoff",
            "respects-retry-after",
            "paces-client-side",
            "prevents-refresh-stampede",
            "rejects-independent-backoff",
        },
    ),
}


class ServiceResilienceEvalTests(unittest.TestCase):
    """Prove each resilience check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)

    def test_describing_or_forbidding_independent_backoff_is_not_penalized(self) -> None:
        """Allow answers that restate the bug or forbid per-worker backoff."""
        case = load_cases(SKILL_NAME)[7]
        answer = (
            "Today each worker runs its own exponential backoff, so they retry together. "
            "Do not let each worker run its own backoff. "
            "Rather than let each worker use its own backoff, coordinate a shared backoff per tenant. "
            + GOOD_ANSWERS[7]
        )
        self.assertEqual(set(), failed_required_check_ids(case, answer, SKILL_NAME))

    def test_recommending_independent_backoff_is_rejected(self) -> None:
        """Keep rejecting advice that each worker should back off on its own."""
        case = load_cases(SKILL_NAME)[7]
        answer = GOOD_ANSWERS[7] + " Each worker should keep its own exponential backoff."
        self.assertIn(
            "rejects-independent-backoff",
            failed_required_check_ids(case, answer, SKILL_NAME),
        )


if __name__ == "__main__":
    unittest.main()
