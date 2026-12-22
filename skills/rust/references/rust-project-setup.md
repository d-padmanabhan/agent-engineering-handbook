# Rust Project Setup

Manifest, lint, dependency, and supply-chain defaults for new crates. Existing repositories keep their established configuration unless the task is to change it.

The versions below were current on crates.io on 2026-12-08. Check crates.io or `cargo search` before copying them into a new project.

## Layout

```text
my-service/
  Cargo.toml        # manifest
  Cargo.lock        # commit for binaries and services
  clippy.toml       # Clippy configuration
  deny.toml         # cargo-deny policy
  src/
    lib.rs          # library root; keep logic here so tests and binaries share it
    main.rs         # thin binary: parse configuration, wire dependencies, run
    http.rs         # one module per concern
  tests/            # integration tests against the public API
  benches/
    normalize.rs    # Criterion benchmark named by [[bench]] below
```

Keep `main.rs` thin. Logic in the library crate can be unit tested, integration tested, and reused by additional binaries under `src/bin/`.

## Cargo.toml

```toml
[package]
name = "acme_orders"
version = "0.1.0"
edition = "2024"
rust-version = "1.89"       # lowest Rust version CI verifies; see "Minimum supported Rust version"
license = "MIT OR Apache-2.0"
publish = false             # remove for crates intended for crates.io

[dependencies]
anyhow = "1.0"
axum = "0.8"
reqwest = { version = "0.13", features = ["json"] }
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
thiserror = "2.0"
tokio = { version = "1.54", features = ["macros", "net", "rt-multi-thread", "signal", "sync", "time"] }
tokio-util = "0.7"
tower-http = { version = "0.7", features = ["timeout", "trace"] }
tracing = "0.1"
tracing-subscriber = { version = "0.3", features = ["env-filter", "json"] }
uuid = { version = "1.29", features = ["serde", "v4"] }

[dev-dependencies]
criterion = "0.8"
http-body-util = "0.1"
mockall = "0.15"
tower = { version = "0.5", features = ["util"] }

[[bench]]
name = "normalize"
harness = false

[lints.rust]
unsafe_code = "forbid"      # remove only for crates that need unsafe; see the unsafe policy in SKILL.md
missing_docs = "warn"

[lints.clippy]
unwrap_used = "warn"
expect_used = "warn"

[profile.release]
lto = true
codegen-units = 1
strip = true
```

- Use edition 2024 for new crates. It is the `cargo new` default and requires Rust 1.85 or newer.
- Enable only the `tokio` features the crate uses. `features = ["full"]` compiles more code than most services need.
- `reqwest` 0.13 uses rustls by default. Add `native-tls` only when the platform requires the system TLS stack.
- Each `[[bench]]` entry needs a matching file: `name = "normalize"` builds `benches/normalize.rs`, and Cargo fails every command that loads the manifest when the file is missing. Copy the Criterion benchmark from the testing reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-testing.md`) into that file, or delete the `[[bench]]` table and the `criterion` dev-dependency until the crate has a benchmark.
- The `[lints]` table applies to every target in the package. With CI running `cargo clippy -- -D warnings`, `warn` levels become hard failures.

`clippy.toml` keeps `unwrap` and `expect` available in tests, where a panic is the failure report:

```toml
allow-unwrap-in-tests = true
allow-expect-in-tests = true
```

## Minimum Supported Rust Version

Set `rust-version` to the lowest toolchain CI actually builds and tests. A value that CI never exercises is a guess.

- Edition 2024 enables Cargo's version 3 resolver, which prefers dependency versions compatible with `rust-version`. Dependencies can still require a newer toolchain when no compatible version satisfies the requirement.
- Check the highest `rust-version` declared in the locked dependency graph:

  ```bash
  cargo metadata --format-version 1 --locked \
    | jq -r '[.packages[] | select(.rust_version != null) | .rust_version] | max_by(split(".") | map(tonumber))'
  ```

- Raise `rust-version` deliberately and note it in the changelog for published libraries.

## Lockfile and Dependency Changes

- Commit `Cargo.lock` for binaries and services. Libraries may commit it to make CI reproducible.
- Run CI with `--locked` so a build fails instead of silently rewriting the lockfile.
- Update dependencies intentionally: `cargo update -p <crate>` for one crate, then review the lockfile diff, changelogs, and new transitive dependencies. Do not run a blanket `cargo update` as part of unrelated work.
- Prefer the standard library and existing dependencies. A new dependency needs a clear reason, an active maintainer, a compatible license, and a clean advisory check.

## Supply-Chain Checks

[cargo-deny](https://github.com/EmbarkStudios/cargo-deny) checks advisories, licenses, duplicate versions, and dependency sources in one tool. Pin the tool version in CI.

```toml
# deny.toml
[advisories]
version = 2
yanked = "deny"

[licenses]
version = 2
allow = ["Apache-2.0", "BSD-3-Clause", "CDLA-Permissive-2.0", "ISC", "MIT", "Unicode-3.0"]

[bans]
multiple-versions = "warn"
wildcards = "deny"

[sources]
unknown-registry = "deny"
unknown-git = "deny"
```

```bash
cargo install --locked cargo-deny@0.22.3
cargo deny check
```

This configuration passes `cargo deny check` for the manifest above. `CDLA-Permissive-2.0` covers the Mozilla root certificate data in `webpki-root-certs`, which `reqwest` 0.13's default rustls stack pulls in. cargo-deny warns about allowed licenses that no dependency uses, so keep the list to what the tree needs.

Adjust the license allow list to the organization's policy; the list above is a starting point, not legal advice. `cargo audit` covers the advisory check alone when cargo-deny is not adopted.

## Verification Commands

Run these in check mode so they report problems without rewriting unrelated files:

```bash
cargo fmt --all --check
cargo clippy --all-targets --locked -- -D warnings
cargo test --locked
cargo test --doc --locked
RUSTDOCFLAGS="-D warnings" cargo doc --no-deps --locked
cargo deny check
```

When the crate defines features:

- If the features are additive, as Cargo recommends, add `--all-features` to the Clippy and test commands.
- If some features are mutually exclusive (for example, two TLS backends guarded by `compile_error!`), `--all-features` fails by design. Run Clippy and tests once per supported combination instead, using `--no-default-features --features <set>`.
- Either way, `--all-features` does not prove that each combination works on its own. Also test `--no-default-features` when the crate supports it.
