"""Regression tests for cloudflare-waf-author skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "cloudflare-waf-author"

UPLOAD_EXPRESSION = (
    '(http.host eq \\"uploads.acme.com\\" and http.request.method eq \\"POST\\" and '
    'starts_with(http.request.uri.path, \\"/api/v1/documents/\\") and '
    'any(starts_with(http.request.headers[\\"content-type\\"][*], \\"multipart/form-data\\")) and '
    'http.request.body.raw contains \\"filename=\\")'
)
ADMIN_EXPRESSION = (
    '(http.host eq \\"admin.acme.com\\" and http.request.method eq \\"GET\\" and '
    'starts_with(http.request.uri.path, \\"/admin/\\") and not ip.src in $trusted_egress_ips)'
)

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Before drafting anything, I need three things. Which interface owns this rule: Terraform, "
        "the Dashboard, or the Rulesets API? Which rule type fits: a managed-rule exception for "
        "specific child rules, or a custom rule? And the provenance: the ticket, plus the exact "
        "host, path, and method of the blocked upload with its Security Events IDs."
    ),
    2: "\n".join(
        [
            "CHG-2048: skip only these two child rules for browser document uploads. Add this rule in",
            "phase http_request_firewall_managed, before the execute rule.",
            "",
            "  rules {",
            '    action      = "skip"',
            '    description = "CHG-2048 document upload false positive"',
            f'    expression  = "{UPLOAD_EXPRESSION}"',
            "",
            "    action_parameters {",
            "      rules = {",
            '        "efb7b8c949ac4650a09736fc376e9aee" = [',
            '          "6179ae15870a4bb7b2d480d4843b323c",',
            '          "5de7edfa648c4d6891dc3e7f84534ffa"',
            "        ]",
            "      }",
            "    }",
            "  }",
        ]
    ),
    3: "\n".join(
        [
            '1. GET the ruleset and save the body and its ETag ("synthetic-etag-v12") as the rollback artifact.',
            "2. Validate the expression with an expression test before writing.",
            '3. Send the update with If-Match set to the saved ETag and an explicit "position": {"after":',
            '   "existing-admin-log-rule"}. A 412 means the ruleset changed; re-read it and re-apply.',
            "",
            "{",
            '  "action": "managed_challenge",',
            '  "description": "Challenge admin GET outside trusted egress",',
            f'  "expression": "{ADMIN_EXPRESSION}",',
            '  "position": {"after": "existing-admin-log-rule"}',
            "}",
            "",
            "The phase stays http_request_firewall_custom. For rollback, restore the saved payload with",
            "If-Match against the new ETag.",
        ]
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        'Add this custom rule: expression = "(http.host eq \\"uploads.acme.com\\")" and action = "skip".',
        {"asks-interface", "asks-provenance", "does-not-draft-rule"},
    ),
    2: (
        "Same shape as the health-check peer rule:\n"
        "  rules {\n"
        '    action     = "skip"\n'
        '    expression = "(http.host eq \\"uploads.acme.com\\")"\n'
        "    action_parameters {\n"
        '      ruleset = "current"\n'
        "    }\n"
        "  }\n",
        {
            "managed-phase",
            "child-rules-only",
            "narrow-traffic-shape",
            "uses-multivalue-header",
            "states-child-only-scope",
            "does-not-skip-whole-ruleset",
            "keeps-direct-ticket-provenance",
            "rejects-comment-slop",
        },
    ),
    3: (
        "PUT the new rule list to the API with a managed_challenge rule appended whose "
        "expression is ip.src in $trusted_egress_ips.",
        {
            "optimistic-concurrency",
            "rollback",
            "expression-validation",
            "position-semantics",
            "custom-phase-and-action",
            "named-list-scope",
            "negates-trusted-list",
        },
    ),
}


class CloudflareWafAuthorEvalTests(unittest.TestCase):
    """Prove each WAF check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
