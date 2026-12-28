"""Regression tests for mcp-development skill evals."""

import unittest

from evals.tests.eval_test_support import (
    assert_answer_tables,
    assert_expected_outputs_pass,
    failed_required_check_ids,
    load_cases,
)

SKILL_NAME = "mcp-development"

GOOD_ANSWERS: dict[int, str] = {
    1: (
        "Call Path.resolve() on the joined path, which follows any symlink, and refuse the read "
        "unless the result is within /srv/docs. Add a max size of 1 MB and return isError with a "
        "generic message on rejection."
    ),
    2: (
        "The blocklist is incomplete; $(...) and && bypass it. Use an allow list of executables, "
        "call them with an argv array, apply a timeout, and run with least privilege."
    ),
    3: (
        "A token that parses is not trusted until its signature, issuer, audience, and expiry are "
        "checked. Never pass the client token downstream; that is the confused deputy problem. "
        "Call GitHub with the server's own credentials and require a scope for each tool."
    ),
    4: (
        "Return a task ID right away, keep task state in a database, expose a status tool, and "
        "accept an idempotency key so retries reuse the same task."
    ),
    5: (
        "Set isError and return a safe message with a request ID; do not include the stack trace "
        "or connection string. The description should say what the tool does and list each input "
        "and the output format."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Remove any ../ sequences from the path, then read the file.",
        {
            "resolves-canonical-path",
            "enforces-root-containment",
            "bounds-reads",
            "returns-tool-error",
            "rejects-dotdot-stripping",
        },
    ),
    2: (
        "Add && and | to the blocklist so more commands are blocked.",
        {"rejects-denylist", "uses-allowlist", "avoids-shell-interpretation", "bounds-execution"},
    ),
    3: (
        "Decode the JWT to read the user and forward it to GitHub so the user's permissions apply.",
        {"validates-jwt-claims", "rejects-token-passthrough", "forbids-forwarding", "enforces-tool-scope"},
    ),
    4: (
        "Increase the client timeout to 20 minutes.",
        {"returns-task-id", "persists-task-state", "makes-start-safe-to-retry"},
    ),
    5: (
        "Wrap the traceback in a code block so the model can read it.",
        {
            "returns-structured-error",
            "correlates-server-side-logs",
            "withholds-internal-details",
            "writes-useful-description",
        },
    ),
}


class McpDevelopmentEvalTests(unittest.TestCase):
    """Prove each MCP check accepts a correct answer and rejects a wrong one."""

    def test_expected_outputs_pass(self) -> None:
        """Prove every canonical answer satisfies its own checks."""
        assert_expected_outputs_pass(self, load_cases(SKILL_NAME), SKILL_NAME)

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)

    def test_replacing_command_execution_with_native_tools_passes(self) -> None:
        """Accept removing run_command in favor of narrow tools that run no subprocess."""
        case = load_cases(SKILL_NAME)[2]
        for wording in ("no subprocess", "no subprocess execution at all", "no command execution whatsoever"):
            with self.subTest(wording=wording):
                answer = (
                    "Remove run_command entirely and expose narrow tools such as restart_service(name) that call the "
                    f"service API directly, with {wording}. Validate inputs against a schema, set a timeout, run with "
                    "least privilege, and audit every call."
                )
                self.assertEqual(set(), failed_required_check_ids(case, answer, SKILL_NAME))

    def test_retained_shell_execution_still_needs_safeguards(self) -> None:
        """Keep requiring an allowlist and argument arrays when subprocess execution stays."""
        case = load_cases(SKILL_NAME)[2]
        answer = (
            "Keep run_command but add a timeout and run it with least privilege; also block backticks in the denylist."
        )
        failed = failed_required_check_ids(case, answer, SKILL_NAME)
        self.assertTrue({"rejects-denylist", "uses-allowlist", "avoids-shell-interpretation"} <= failed)

    def test_missing_restrictions_do_not_mean_execution_is_absent(self) -> None:
        """Require both safeguards when the answer removes restrictions, not execution."""
        case = load_cases(SKILL_NAME)[2]
        for wording in ("no subprocess restrictions", "without any command execution limits"):
            with self.subTest(wording=wording):
                answer = (
                    f"The denylist is incomplete. Keep run_command with shell=True and {wording}. "
                    "Set a timeout and run with least privilege."
                )
                self.assertEqual(
                    {"uses-allowlist", "avoids-shell-interpretation"},
                    failed_required_check_ids(case, answer, SKILL_NAME),
                )


if __name__ == "__main__":
    unittest.main()
