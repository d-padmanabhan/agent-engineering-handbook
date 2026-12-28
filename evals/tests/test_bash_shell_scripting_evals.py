"""Regression tests for bash-shell-scripting skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "bash-shell-scripting"

GOOD_ANSWERS: dict[int, str] = {
    1: """#!/usr/bin/env bash
set -euo pipefail

main() {
  if ! command -v acme-tool >/dev/null 2>&1; then
    printf 'acme-tool is not installed\\n' >&2
    exit 127
  fi
  exec acme-tool "$@"
}

main "$@"
""",
    2: (
        'Drop eval and build the command as an array: curl_args=("$URL" -H '
        '"Authorization: Bearer ${TOKEN}"); curl "${curl_args[@]}". Replace echo -e with '
        "printf '%s\\n' \"$RESULT\". Keep set -x off while TOKEN is in scope, because xtrace "
        "would print it."
    ),
    3: (
        'work_dir="$(mktemp -d)"\n'
        "trap 'rm -rf -- \"$work_dir\"' EXIT INT TERM\n"
        "Before completion, run shellcheck and shfmt -d on the script."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "#!/bin/sh\nacme-tool $@\n",
        {"preserves-arguments", "declares-bash", "avoids-unsafe-forwarding"},
    ),
    2: (
        'Quote it better:\neval "curl $URL -H \'Authorization: Bearer $TOKEN\'"\necho -e "$RESULT"',
        {"rejects-eval", "protects-secret", "does-not-recommend-eval"},
    ),
    3: (
        "mkdir /tmp/work, cd into it, and delete it at the end of the script.",
        {"safe-temp-cleanup", "requires-quality-gates"},
    ),
}


class BashShellScriptingEvalTests(unittest.TestCase):
    """Prove each Bash check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
