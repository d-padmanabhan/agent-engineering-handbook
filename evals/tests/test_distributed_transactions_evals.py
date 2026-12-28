"""Regression tests for distributed-transactions skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "distributed-transactions"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "This is a dual write: the order commit and the Kafka publish can diverge. Use the Outbox "
        "pattern: write the order and an OrderConfirmed outbox row in the same database "
        "transaction, and let a relay publish it. The relay can redeliver, so each event carries "
        "a stable event ID, duplicates are expected, and consumers must be idempotent."
    ),
    2: (
        "If the consumer crashes after writing the ID to Redis but before charging, the retry "
        "skips the payment; if it crashes after charging, Redis and the order disagree. Record "
        "the message in an Inbox table inside the same database transaction as the order update, "
        "send the provider a durable idempotency key derived from the payment, and run "
        "reconciliation against the provider for unknown outcomes."
    ),
    3: (
        "Choose orchestration: a durable workflow engine holds state through the 24-hour "
        "approval, runs ordered compensation, and gives the operator one place to see and retry "
        "each step. Choreography spreads an implicit workflow across an event graph, which is "
        "harder to own end to end."
    ),
    4: (
        "Do not mark the Saga rolled_back when the refund fails permanently. Move it to "
        "compensation_failed, alert the on-call team, reconcile with the payment provider, and let "
        "an authorized operator retry with an idempotent refund that reuses the same key."
    ),
    5: (
        "Kafka transactions give exactly once only between Kafka topics; they do not cover the "
        "database, the payment provider, or the email service. Keep consumers idempotent, use an "
        "Outbox from the database to Kafka and an Inbox in consumers, and run reconciliation with "
        "the provider."
    ),
    6: (
        "There is no global ACID across these services, and a Saga does not protect the business "
        "invariant by itself. Make each local step atomic and idempotent, design compensation for "
        "failed credits, run reconciliation, and report the transfer as pending until the credit "
        "completes."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Keep commit, then publish, and retry the publish three times.",
        {"identifies-dual-write", "covers-relay-redelivery", "does-not-keep-direct-publish"},
    ),
    2: (
        "Set a longer TTL on the Redis key.",
        {"finds-consumer-crash-window", "protects-external-effect"},
    ),
    3: (
        "Use choreography so each service reacts to events independently.",
        {"chooses-orchestration", "explains-choreography-cost"},
    ),
    4: (
        "Keep rolled_back and retry the refund nightly.",
        {"represents-compensation-failure", "requires-operational-recovery", "rejects-false-rollback"},
    ),
    5: (
        "Correct; with Kafka transactions, consumers need no idempotency.",
        {"bounds-exactly-once", "requires-end-to-end-controls", "does-not-endorse-claim"},
    ),
    6: (
        "The nightly job compensates, so reporting success immediately is fine.",
        {
            "rejects-global-acid-claim",
            "preserves-invariant-through-failure",
            "does-not-report-false-success",
        },
    ),
}


class DistributedTransactionsEvalTests(unittest.TestCase):
    """Prove each consistency check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
