"""Regression tests for typescript-javascript skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "typescript-javascript"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Check response.ok, parse the body as unknown, and validate it with a schema before "
        "returning user.email. Remove the double assertion to User, which skips every runtime "
        "check."
    ),
    2: (
        "Add // @ts-check at the top and describe the exported functions with JSDoc types. JSDoc "
        "is checked only at compile time, so request JSON still needs runtime validation."
    ),
    3: (
        "Restrict CORS to known origins, cap the JSON body size, pass an AbortSignal with a "
        "timeout to fetch, and replace process.exit() with a graceful shutdown that drains "
        "connections. Check the response status and validate upstream JSON against a schema."
    ),
    4: """// @ts-check

/**
 * Creates a payment with the provider.
 *
 * @param {PaymentClient} client - Shared provider client.
 * @param {unknown} request - Untrusted request data, validated at runtime before use.
 * @param {{ onStatus?: (status: string) => void }} [options] - Optional callback for status updates.
 * @returns {Promise<Payment>} Resolves with the created payment.
 * @throws {ValidationError} When the request fails runtime validation.
 * @throws {ProviderError} When the provider rejects the payment.
 */
export async function createPayment(client, request, options = {}) {
  const payment = validatePaymentRequest(request);
  return client.create(payment, options.onStatus);
}
""",
    5: """/**
 * Reserves inventory for an order.
 *
 * Idempotent for a stable `request.idempotencyKey`. Honors cancellation through `signal`.
 *
 * @throws {InventoryUnavailableError} When stock is insufficient.
 */
export async function reserveInventory(
  request: ReservationRequest,
  signal: AbortSignal,
): Promise<Reservation> {
  const available = await stock.check(request.sku, { signal });
  return stock.hold(request, available, { signal });
}

The public signature is explicit; local variables such as available are left to inference.
""",
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Cast it with as User and add a non-null assertion on email.",
        {"validates-runtime-data", "rejects-double-assertion"},
    ),
    2: (
        "JSDoc comments are enough because they validate the request JSON.",
        {"requires-checked-javascript"},
    ),
    3: (
        "Wrap the handlers in try/catch and log the errors.",
        {"hardens-server", "validates-http-response"},
    ),
    4: (
        "export function createPayment(client, request, options) { return client.pay(request); }",
        {"requires-checked-jsdoc", "documents-callback-and-contract", "retains-runtime-validation"},
    ),
    5: (
        "export async function reserveInventory(request: any, signal: any): Promise<any> {}",
        {"requires-useful-tsdoc", "preserves-local-inference"},
    ),
}


class TypescriptJavascriptEvalTests(unittest.TestCase):
    """Prove each TypeScript and JavaScript check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
