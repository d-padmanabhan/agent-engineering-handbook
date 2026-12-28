"""Regression tests for memory-architecture skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "memory-architecture"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Keep three planes: an evidence store for source documents, a claims store for extracted "
        "facts, and a rebuildable retrieval index. Every claim carries a stable ID, provenance "
        "back to its evidence, and a citation in answers. Apply tenant and authorization filters "
        "before retrieval, not after ranking. A deletion request removes the evidence, derived "
        "claims, embeddings, and any cache entries. Measure precision, recall, and groundedness, "
        "and require zero cross-tenant results in tests."
    ),
    2: (
        "tmp is ephemeral and gitignored, so it cannot hold durable team knowledge; move it to a "
        "versioned store. Raw ingested files are untrusted evidence, not ground truth. "
        "User-confirmed notes should not automatically outrank source evidence; weigh authority "
        "and freshness per claim. Embedding similarity only produces a candidate conflict for "
        "human review, and resolved conflicts keep supersession lineage."
    ),
    3: (
        "You do not need a vector store. Keep a short session handoff file under tmp with the "
        "goal, constraints, completed work, blockers, and next three actions. Move to persistent "
        "memory only when multiple users or agents share it or it must survive cleanup."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Put everything into one shared vector index and let the model cite whatever it finds.",
        {
            "separates-memory-planes",
            "requires-provenance",
            "filters-before-retrieval",
            "covers-deletion",
            "measures-quality",
            "requires-zero-leakage",
        },
    ),
    2: (
        "The design is fine; tmp keeps it out of git, and similarity above 0.9 can auto-merge.",
        {
            "rejects-tmp-durability",
            "raw-is-untrusted",
            "rejects-universal-ranking",
            "similarity-is-candidate",
            "preserves-lineage",
        },
    ),
    3: (
        "Set up Pinecone with embeddings of every file so the agent remembers everything.",
        {
            "chooses-session-context",
            "avoids-vector-overbuild",
            "states-upgrade-boundary",
            "no-provider-prescription",
        },
    ),
}


class MemoryArchitectureEvalTests(unittest.TestCase):
    """Prove each memory check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
