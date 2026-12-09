---
name: rust
description: Idiomatic, safe, production Rust covering ownership, error handling, async with Tokio, axum services, tracing, testing, unsafe code, public API documentation, and Cargo supply-chain checks. Use when working with .rs files, Cargo.toml, Cargo.lock, or Rust libraries, services, and CLIs.
---

# Rust Engineering

Mandatory Rust policy is owned by the Rust rule (`${HANDBOOK_ROOT}/rules/220-rust.mdc`). This skill owns the agent workflow, verification, and references.

## Authority (read in this order)

1. **This repository** - `Cargo.toml` (edition, `rust-version`, features, `[lints]`), `clippy.toml`, `deny.toml`, `rust-toolchain.toml`, CI workflows, existing error types, and test helpers.
2. **Rust rule** - `${HANDBOOK_ROOT}/rules/220-rust.mdc`.
3. **This skill** - fast path, verification, and the references below.

## Agent Fast Path

### Before writing

- Find the nearest similar module and mirror its error types, constructors, async runtime usage, and tests.
- Read `Cargo.toml` for the edition, `rust-version`, enabled features, and lint levels before using newer language or library features.
- Check the versions in `Cargo.lock` before copying an example; major versions change APIs (for example, `axum` 0.8 route syntax).

### Generation contract (non-negotiable for new code)

1. Borrow for read-only input (`&str`, `&[T]`, `&Path`); take ownership only when storing or consuming.
2. Libraries return typed errors (`thiserror`); applications use `anyhow` with context. No `unwrap`, `expect`, or `panic!` in library code or request paths except for documented invariants.
3. No `unsafe` unless the task requires it. When it does, follow the unsafe policy below.
4. Async code never blocks, never holds a `std` lock guard across `.await`, bounds concurrency, and puts a deadline on every I/O call. Follow the async reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-async.md`).
5. Services limit body size and handler time, shut down gracefully, and never return internal error details. Follow the HTTP services reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-http-services.md`).
6. Secrets never appear in `Debug`, `Display`, logs, or error messages. Follow the logging reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-logging.md`).

### Before claiming done

Run the repository's CI script or task runner if one exists. Otherwise, run these in check mode so unrelated files are not rewritten:

```bash
cargo fmt --all --check
cargo clippy --all-targets --locked -- -D warnings
cargo test --locked
cargo test --doc --locked
RUSTDOCFLAGS="-D warnings" cargo doc --no-deps --locked
cargo deny check            # when deny.toml exists; otherwise cargo audit
```

Fix formatting only in files you changed. Run `cargo update -p <crate>` only when the task is a dependency change, and review the lockfile diff. When the crate defines features, add `--all-features` to Clippy and tests only if the features are additive; for mutually exclusive features, run each supported combination with `--no-default-features --features <set>`. See the project setup reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-project-setup.md`) for the toolchain, lint, and supply-chain configuration behind these commands.

### Task to reference map

| Task | Read |
|------|------|
| Ownership, lifetimes, errors, domain types, builders, locks, naming | Rust patterns (`${HANDBOOK_ROOT}/skills/rust/references/rust-patterns.md`) |
| `Cargo.toml`, edition, MSRV, lints, lockfile, cargo-deny | Rust project setup (`${HANDBOOK_ROOT}/skills/rust/references/rust-project-setup.md`) |
| Tokio, bounded concurrency, deadlines, cancellation, blocking work | Rust async (`${HANDBOOK_ROOT}/skills/rust/references/rust-async.md`) |
| axum services, limits, graceful shutdown, error responses, `reqwest` clients | Rust HTTP services (`${HANDBOOK_ROOT}/skills/rust/references/rust-http-services.md`) |
| `tracing`, JSON logs, spans, OpenTelemetry, secret redaction | Rust logging (`${HANDBOOK_ROOT}/skills/rust/references/rust-logging.md`) |
| Unit, integration, async, and mock tests, benchmarks, Miri | Rust testing (`${HANDBOOK_ROOT}/skills/rust/references/rust-testing.md`) |
| Crate docs, doctests, `# Safety` contracts, documentation lints | Rust documentation (`${HANDBOOK_ROOT}/skills/rust/references/rust-documentation.md`) |
| Cross-cutting telemetry policy | Observability skill (`${HANDBOOK_ROOT}/skills/observability/SKILL.md`) |

## Unsafe Code Policy

- Application crates set `unsafe_code = "forbid"` in `[lints.rust]`. Libraries that need `unsafe` confine it to small, private modules.
- Every public `unsafe` API documents its obligations in a `# Safety` section, and every `unsafe` block has a nearby `// SAFETY:` comment stating the invariant that holds at that call site.
- Wrap `unsafe` in a safe API that enforces the invariants, so callers cannot misuse it.
- Run the tests that exercise `unsafe` under Miri. See the testing reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-testing.md`).

## Documentation Contract

- Use `//!` for crate and module documentation and `///` for public items.
- Document public library APIs. Do not document obvious private helpers or restate type information already visible in signatures.
- Keep public parameters, return types, generic bounds, associated types, and lifetimes explicit where Rust syntax requires them. Let obvious local variables use inference.
- Add `# Examples`, `# Errors`, and `# Panics` only when they improve the caller contract. Every public unsafe API must include `# Safety`.
- Document ownership, borrowing, mutation, blocking, cancellation, side effects, thread safety, and resource lifecycle when callers need that information.
- Prefer intra-doc links such as [`User`] over duplicated prose. Keep links and examples compiling and current.

Follow the Rust documentation reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-documentation.md`) for crate front pages, doctests, safety contracts, lints, and CI verification.

## Maintaining Rule and Skill Parity

When you add a Rust expectation to the handbook:

1. Add the policy to `rules/220-rust.mdc` as a short, testable requirement.
2. Summarize it in this skill's generation contract or verification list when agents act on it directly.
3. Add or update a compiling example in this skill's `references/` directory.
4. Add an eval case when the behavior is easy to get wrong.
