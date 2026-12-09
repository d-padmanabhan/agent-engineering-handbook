---
name: rust
description: Rust systems programming best practices for safe, concurrent, production code. Covers ownership and borrowing, error handling, async, public API documentation, unsafe safety contracts, and Cargo tooling. Use when working with .rs files or Cargo.toml, or when asking about Rust development.
---

# Rust Systems Programming

Mandatory Rust policy is owned by the Rust rule (`${HANDBOOK_ROOT}/rules/220-rust.mdc`). This skill owns workflows, examples, and references.

## Documentation and Public API Contract

- Use `//!` for crate and module documentation and `///` for public items.
- Document public library APIs. Do not document obvious private helpers or restate type information already visible in signatures.
- Keep public parameters, return types, generic bounds, associated types, and lifetimes explicit where Rust syntax requires them. Let obvious local variables use inference.
- Add `# Examples`, `# Errors`, and `# Panics` only when they improve the caller contract. Every public unsafe API must include `# Safety`.
- Document ownership, borrowing, mutation, blocking, cancellation, side effects, thread safety, and resource lifecycle when callers need that information.
- Put a nearby `// SAFETY:` comment before each unsafe block to state the invariant that makes the operation valid.
- Prefer intra-doc links such as [`User`] over duplicated prose. Keep links and examples compiling and current.

Follow the [Rust documentation reference](references/rust-documentation.md) for crate front pages, doctests, safety contracts, lints, and CI verification.

## Essential Commands

```bash
cargo new my-project          # Create new project
cargo build --release         # Build optimized
cargo test                    # Run tests
cargo test --doc              # Run documentation tests
cargo doc --no-deps           # Build crate documentation
cargo clippy                  # Linting
cargo fmt                     # Format code
cargo audit                   # Security audit
```

## Critical Patterns

```rust
// 1. Ownership - each value has one owner
let s1 = String::from("hello");
let s2 = s1;  // s1 moved to s2
// println!("{}", s1);  // Error: value borrowed after move

// 2. Borrowing - references don't take ownership
fn calculate_length(s: &String) -> usize {
    s.len()
}
let s1 = String::from("hello");
let len = calculate_length(&s1);
println!("{} has length {}", s1, len);  // s1 still valid

// 3. Result for error handling
fn parse_number(s: &str) -> Result<i32, ParseIntError> {
    s.parse::<i32>()
}

// Use ? for propagation
fn read_file(path: &str) -> Result<String, std::io::Error> {
    let contents = std::fs::read_to_string(path)?;
    Ok(contents)
}

// 4. Option for nullable values
fn find_user(id: u32) -> Option<User> {
    if id == 0 { None } else { Some(User { id }) }
}
```

## Error Handling

```rust
use thiserror::Error;

#[derive(Error, Debug)]
pub enum AppError {
    #[error("User not found: {0}")]
    NotFound(String),

    #[error("Database error: {0}")]
    Database(#[from] sqlx::Error),

    #[error("Invalid input: {0}")]
    Validation(String),
}

// Use anyhow for applications, thiserror for libraries
fn process_user(id: &str) -> anyhow::Result<User> {
    let user = find_user(id)
        .ok_or_else(|| anyhow::anyhow!("User {} not found", id))?;
    Ok(user)
}
```

## Detailed References

- [Rust documentation](references/rust-documentation.md) - crate docs, `///` and `//!`, safety contracts, doctests, lints
- [Rust patterns](references/rust-patterns.md) - ownership, lifetimes, error handling, async, iterators, testing, Cargo
