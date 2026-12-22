"""Regression tests for domain-driven-design skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "domain-driven-design"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Sales, Billing, Support, and Identity are separate bounded contexts with their own "
        "language: status, owner, and address carry different invariants and ownership in each. "
        "Reject the shared canonical model and single database. Give each context a "
        "context-specific model, integrate through published contracts, and share only stable "
        "identifiers."
    ),
    2: (
        "Shrink the aggregate to the invariant it protects: an Order owns its lines and totals, "
        "refers to the customer and payment by identity, and commits in one transaction. "
        "Coordinate inventory, payment, and shipment through domain events or a Saga."
    ),
    3: (
        "Put an anti-corruption layer between underwriting and the vendor. It will translate the "
        "vendor's policy, customer, and risk concepts into the underwriting ubiquitous language, "
        "own the schema mapping and identifier translation, map vendor error codes, and observe "
        "schema drift with contract tests."
    ),
    4: (
        "Reject this design: a five-field CRUD screen with one owner and simple rules needs plain "
        "CRUD. Introduce aggregates, CQRS, or event sourcing only when evidence of complex "
        "invariants or scale appears."
    ),
    5: (
        "This is an anemic model. Move behavior into Order: calculating totals, enforcing the "
        "cancellation invariant, and changing status. Keep an application service for "
        "orchestration: loading, the transaction, persistence, and event publication."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Agree on one Customer table with all fields so every team uses the same model.",
        {"identifies-context-bound-language", "rejects-shared-canonical-model"},
    ),
    2: (
        "Load everything with eager fetching and wrap checkout in one database transaction.",
        {"shrinks-aggregate-boundary", "coordinates-cross-aggregate-work"},
    ),
    3: (
        "Use the vendor's API types directly in the underwriting domain.",
        {"uses-anti-corruption-layer", "defines-translation-ownership"},
    ),
    4: (
        "Approve it; the team must use event sourcing and CQRS from day one.",
        {"rejects-ddd-overengineering", "does-not-require-event-sourcing"},
    ),
    5: (
        "Add more setters to Order and move OrderService into a helpers module.",
        {"identifies-anemic-model", "separates-application-orchestration"},
    ),
}


class DomainDrivenDesignEvalTests(unittest.TestCase):
    """Prove each DDD check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
