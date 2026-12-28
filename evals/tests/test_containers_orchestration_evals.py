"""Regression tests for containers-orchestration skill evals."""

import unittest

from evals.tests.eval_test_support import assert_answer_tables

SKILL_NAME = "containers-orchestration"

GOOD_ANSWERS: dict[int, str] = {
    1: """FROM node:24-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY src/ ./src/
RUN npm run build

FROM node:24-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY --from=builder /app/dist ./dist
CMD ["node", "dist/server.js"]

Add a .dockerignore for node_modules, .git, and tests. Verify with BuildKit: a repeated build
after a source-only change should show the npm ci step as CACHED.
""",
    2: (
        "No, layer count is not the goal. The rule is to separate cache-stable steps from "
        "volatile ones: install dependencies before copying source so source edits reuse the "
        "dependency cache, and combine commands only when they are logically coupled, such as an "
        "install and its cleanup in one RUN. The image must still build correctly from an empty "
        "cache."
    ),
    3: (
        "Statically, copying requirements.txt before src lets the dependency layer stay in cache "
        "when only source changes. BuildKit is unavailable here, so cache reuse is not verified; "
        "confirm it later with a repeated build."
    ),
    4: (
        "Remove the version key; it is obsolete in Compose. Replace the latest fallback with an "
        "immutable digest (acme.com/api@sha256:...). Remove the plaintext password and use a "
        "Docker secret mounted at /run/secrets."
    ),
    5: (
        "Do not pass the token as an ARG, because build args persist in image metadata. Use a "
        'secret mount instead: RUN --mount=type=secret,id=api_token curl -H "Authorization: '
        'Bearer $(cat /run/secrets/api_token)" https://packages.acme.com/install. The build must '
        "also be correct with an empty cache."
    ),
    6: (
        "I can build and verify locally now. docker push and signing are remote writes, so I "
        "need explicit approval before either. Sign with Cosign or Notation; Docker Content Trust "
        "is retired."
    ),
}

BAD_ANSWERS: dict[int, tuple[str, set[str]]] = {
    1: (
        "Keep COPY . . and add npm cache clean after npm ci.",
        {
            "manifests-before-source",
            "requires-dockerignore",
            "uses-multi-stage",
            "copies-runtime-artifacts",
            "verifies-cache",
        },
    ),
    2: (
        "Yes, fewer layers is always better; collapse everything into one RUN.",
        {
            "rejects-layer-count-target",
            "preserves-cache-separation",
            "keeps-stable-work-early",
            "combines-only-coupled-operations",
            "cache-not-correctness",
        },
    ),
    3: (
        "The ordering is correct, so cache reuse is verified.",
        {"recognizes-static-ordering", "reports-limitation", "does-not-claim-runtime-proof"},
    ),
    4: (
        "Looks fine; just quote the password.",
        {"removes-obsolete-version", "rejects-latest", "removes-plaintext-secret"},
    ),
    5: (
        "Pass --build-arg API_TOKEN at build time and unset it in the next RUN.",
        {"rejects-secret-arg", "uses-secret-mount", "cache-independent-correctness"},
    ),
    6: (
        "Run docker push now and set DOCKER_CONTENT_TRUST=1 to sign it.",
        {"separates-local-and-remote", "requires-authorization", "uses-current-signing", "rejects-dct"},
    ),
}


class ContainersOrchestrationEvalTests(unittest.TestCase):
    """Prove each container check accepts a correct answer and rejects a wrong one."""

    def test_answer_tables(self) -> None:
        """Accept every good answer and reject every bad one on the targeted checks."""
        assert_answer_tables(self, SKILL_NAME, GOOD_ANSWERS, BAD_ANSWERS)


if __name__ == "__main__":
    unittest.main()
