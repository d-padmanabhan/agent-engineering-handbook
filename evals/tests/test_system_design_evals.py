"""Regression tests for system-design skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "system-design"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Before designing, I need to know the delivery channels, volumes, latency targets, and "
        "compliance rules. Working assumption: email and push at 10 million messages per day. "
        "Non-goal: marketing campaigns. Proposed SLO: 99.9% of transactional notifications "
        "delivered within 60 seconds, with delivery status tracked per message."
    ),
    2: (
        "120 million uploads per month is about 46 requests per second on average and about 370 "
        "requests per second at the 8x peak. Peak bandwidth is about 370 x 4 MB = 1.5 GB/s. "
        "Storage grows 480 TB per month, about 5.8 PB for 365 days of originals, before "
        "replication and derived thumbnails. These are first-order estimates, so add headroom."
    ),
    3: (
        "Eight synchronous hops multiply latency and reduce availability, and client retries add "
        "load exactly when a dependency is slow, widening the blast radius. Set an end-to-end "
        "deadline, keep only identity, pricing, inventory, and payment on the critical path, make "
        "payment idempotent, and move email and analytics to asynchronous events."
    ),
    4: (
        "The invariant is that confirmation requires a reservation. The inventory service is "
        "authoritative and decrements stock with a conditional write on the row version, so stale "
        "reads cannot oversell. Payment uses an idempotency key; on a timeout the order stays "
        "pending and reconciliation handles a late authorization."
    ),
    5: (
        "Record a baseline of throughput and errors, then extract fulfillment incrementally behind "
        "a compatible interface. Publish order events through an Outbox instead of dual writes, "
        "run the new path in shadow, then canary a slice of traffic. Reconcile old and new "
        "results, keep a tested rollback, and define exit criteria for each step."
    ),
    6: (
        "Start with a modular monolith on PostgreSQL; 14 services, Kafka, and a mesh add "
        "speculative complexity for 40 requests per second and one team. Revisit when a module "
        "needs independent scaling or a different owner; that is the extraction trigger. Keep "
        "the production basics: observability, security controls, and tested backup and restore."
    ),
    7: (
        "The isolation is not real: every cell uses a shared database and a shared control plane, "
        "so their failures are correlated. Give each cell its own data store, route with a "
        "per-cell, last-known-good placement map, and add a test that takes down one cell and the "
        "control plane to prove containment."
    ),
    8: (
        "Keep a thin routing layer that reads a versioned, last-known-good tenant map, separate "
        "from the placement control plane. While the control plane is down, routing keeps serving "
        "the last map, which is static stability; validation rejects corrupt or uncertain changes "
        "and publication stays conservative. A cell outage leaves other cells unaffected; test "
        "both failures."
    ),
    9: (
        "Copy data to the new cell as a non-authoritative replica, reconcile until it catches up, "
        "then transfer write authority with a fence that rejects stale writes from the old cell. "
        "Failing every tenant from a dead cell into healthy cells can overload them; check "
        "headroom, throttle the move, and run the evacuation in controlled waves."
    ),
    10: (
        "Define the denominator for 99.99% and every exclusion. Split the 500 ms into a latency "
        "budget per hop, multiply the availability of serial dependencies, and set a retry budget. "
        "Shared identity, DNS, the control plane, and the deployment pipeline are hidden common "
        "domains. Before approval, require a failover exercise with measured results."
    ),
    11: (
        "Apply per-tenant concurrency limits and fair scheduling, with bounded queues and alerts "
        "on queue age. Under overload, shed new batch work, reject with a clear retry time, cancel "
        "abandoned jobs, and tell each user that their report is waiting behind a backlog."
    ),
    12: (
        "Six services owned by one team, with one shared database, one deployment pipeline, and "
        "one on-call rotation, add cognitive load without independence. Keep billing as a modular "
        "component, set measurable extraction triggers such as independent scaling or a different "
        "owner, and split only when one is met."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Use Kafka, a microservice per channel, and Kubernetes.",
        {"frames-unknowns", "asks-material-questions"},
    ),
    2: (
        "Use S3 and a CDN; it will scale.",
        {"shows-capacity-arithmetic", "states-estimation-limits", "covers-overhead"},
    ),
    3: (
        "Add more replicas to each service.",
        {"finds-chain-risks", "proposes-bounded-corrections"},
    ),
    4: (
        "Read stock from the cache and confirm the order if it looks available.",
        {"protects-inventory-invariant", "handles-payment-uncertainty"},
    ),
    5: (
        "Rewrite fulfillment as a new service and switch over on a weekend.",
        {"plans-incremental-migration", "avoids-unsafe-dual-write", "preserves-validation-and-recovery"},
    ),
    6: (
        "Good plan; future scale justifies the microservices.",
        {"rejects-premature-distribution", "defines-evolution-trigger", "retains-production-basics"},
    ),
    7: (
        "The cells are isolated because they run in separate namespaces.",
        {"rejects-fake-isolation", "requires-real-cell-contract"},
    ),
    8: (
        "Route every request through the control plane so mappings are always current.",
        {"separates-routing-planes", "requires-static-stability"},
    ),
    9: (
        "Stop the tenant, copy the database, and point DNS at the new cell.",
        {"transfers-authority-safely", "prevents-failover-cascade"},
    ),
    10: (
        "Active-active means 99.99% is guaranteed.",
        {"tests-slo-feasibility", "finds-correlated-domains"},
    ),
    11: ("Autoscale the workers.", {"enforces-fair-bounds", "defines-degraded-outcome"}),
    12: (
        "Microservices are best practice, so split billing now.",
        {"finds-operating-model-coupling", "requires-evidence-before-split"},
    ),
}


class SystemDesignEvalTests(unittest.TestCase):
    """Prove each system design check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
