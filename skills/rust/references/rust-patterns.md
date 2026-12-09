# Rust Patterns

General language patterns: ownership, lifetimes, errors, domain types, builders, shared ownership, locking, performance, naming, and common compiler errors. Public library APIs follow the documentation reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-documentation.md`). The examples compile and pass their tests under `cargo clippy --all-targets -- -D warnings`.

## Ownership and Borrowing

Take `&str` for read-only string input and `&mut String` only when the function appends. Clippy's default `ptr_arg` lint rejects `&String` parameters, and a CI gate with `-D warnings` turns that into a failure.

```rust
/// Returns the length of `s` in bytes.
#[must_use]
pub fn calculate_length(s: &str) -> usize {
    s.len()
}

/// Appends `", world!"` to `s` in place.
pub fn append_world(s: &mut String) {
    s.push_str(", world!");
}

let mut s = String::from("hello");
let len = calculate_length(&s); // borrowed; `s` is still usable
append_world(&mut s);
```

- Each value has one owner; assigning or passing by value moves it unless the type is `Copy`.
- Any number of shared borrows (`&T`) or exactly one mutable borrow (`&mut T`) may exist at a time.
- Accept `&[T]` instead of `&Vec<T>` and `&Path` instead of `&PathBuf` for the same reason.
- Accept `impl AsRef<str>` or `impl Into<String>` when callers commonly hold either form; take `String` by value when the function stores it.

## Lifetimes

Add lifetime parameters only when the compiler cannot infer which input a returned reference borrows from.

```rust
/// Returns the longer of two string slices; the result lives as long as both inputs.
#[must_use]
pub fn longest<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() >= y.len() { x } else { y }
}
```

Prefer owned fields (`String`, `Vec<T>`) in structs that outlive a single call. A struct with a lifetime parameter, such as `struct UserRef<'a> { name: &'a str }`, suits short-lived views such as a parser over a borrowed buffer.

## Error Handling

- Libraries define error enums with `thiserror` 2 so callers can match variants. Keep `Display` messages safe to show; attach causes with `#[from]` or `#[source]` so they stay in the error chain.
- Applications use `anyhow` and add context at each boundary. `{error:#}` prints the chain on one line; `{error:?}` prints it with a backtrace when enabled.
- Return `Result` for anything that can fail at run time. Reserve `panic!`, `unwrap`, and `expect` for violated invariants and tests.

```rust
use thiserror::Error;

/// Errors returned by order operations.
#[derive(Debug, Error)]
pub enum OrderError {
    /// No order exists with the requested ID.
    #[error("order {0} not found")]
    NotFound(OrderId),

    /// The request failed validation; the field name is safe to show callers.
    #[error("invalid {0}")]
    InvalidInput(&'static str),

    /// Storage failed. The message stays generic; the cause is kept as the error source.
    #[error("storage failure")]
    Storage(#[from] std::io::Error),
}
```

```rust
use std::path::Path;

use anyhow::Context;

/// Loads configuration, adding the file path to any error.
///
/// # Errors
///
/// Returns an error when the file cannot be read or is not valid JSON.
pub fn load_config(path: &Path) -> anyhow::Result<Config> {
    let raw = std::fs::read_to_string(path)
        .with_context(|| format!("reading config {}", path.display()))?;
    serde_json::from_str(&raw).with_context(|| format!("parsing config {}", path.display()))
}
```

Convert `Option` to `Result` at the point where absence becomes an error: `.ok_or(OrderError::NotFound(id))?`. Use combinators (`map`, `and_then`, `unwrap_or_else`) or `let ... else` for early returns:

```rust
let Some(order) = state.get(id) else {
    return Err(OrderError::NotFound(id));
};
```

## Domain Types: Parse, Then Trust

Deserialize untrusted input into a request type, validate it once, and pass the validated type onward. A newtype makes the validated state visible in signatures.

```rust
use serde::{Deserialize, Serialize};
use uuid::Uuid;

/// Identifier for an order.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(transparent)]
pub struct OrderId(Uuid);

/// A validated, stored order.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Order {
    /// Order identifier.
    pub id: OrderId,
    /// Normalized customer email address.
    pub email: String,
    /// Units ordered, from 1 to 1000.
    pub quantity: u32,
}

/// Unvalidated request body for creating an order.
#[derive(Debug, Deserialize)]
pub struct CreateOrder {
    /// Customer email address as submitted.
    pub email: String,
    /// Units requested as submitted.
    pub quantity: u32,
}

impl CreateOrder {
    /// Validates the request and builds an order with a new ID.
    ///
    /// # Errors
    ///
    /// Returns [`OrderError::InvalidInput`] when the email is implausible or the
    /// quantity is outside 1 to 1000.
    pub fn validate(self) -> Result<Order, OrderError> {
        let email = normalize_email(&self.email);
        if email.len() > 254 || !email.contains('@') {
            return Err(OrderError::InvalidInput("email"));
        }
        if !(1..=1000).contains(&self.quantity) {
            return Err(OrderError::InvalidInput("quantity"));
        }
        Ok(Order {
            id: OrderId::generate(),
            email,
            quantity: self.quantity,
        })
    }
}
```

`#[serde(transparent)]` serializes `OrderId` as the bare UUID, which also lets `axum`'s `Path<OrderId>` parse it. `OrderId` cannot be mixed up with other UUIDs at compile time.

## Generics and Traits

```rust
/// Returns the largest item, or `None` for an empty slice.
#[must_use]
pub fn largest<T: Ord>(items: &[T]) -> Option<&T> {
    items.iter().max()
}
```

`Iterator::max` requires `Ord`. A `PartialOrd` bound does not compile here; for floating-point values use `values.iter().copied().max_by(f64::total_cmp)`.

- Use generics (`impl Trait`, `T: Trait`) for static dispatch and `dyn Trait` when a collection holds different types or compile time matters more than call overhead.
- Derive `Debug`, `Clone`, `PartialEq`, `Eq`, and `Hash` where they are meaningful; implement `Display` for user-facing text. Do not derive `Debug` on types that hold secrets; see the logging reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-logging.md`).
- Implement `Default` only when an obvious default exists. A constructor that generates a random ID is better named `generate()` than `new()`.
- Prefer functions and generics to `macro_rules!`; use a declarative macro only for repetitive syntax that functions cannot express.

## Builders

Use a builder when a type has several optional settings. Validate in `build` and return a `Result` instead of panicking.

```rust
impl ServerSettingsBuilder {
    /// Sets the host name.
    #[must_use]
    pub fn host(mut self, host: impl Into<String>) -> Self {
        self.host = Some(host.into());
        self
    }

    /// Sets the TCP port.
    #[must_use]
    pub fn port(mut self, port: u16) -> Self {
        self.port = Some(port);
        self
    }

    /// Sets the concurrency limit; defaults to 64.
    #[must_use]
    pub fn max_in_flight(mut self, limit: usize) -> Self {
        self.max_in_flight = Some(limit);
        self
    }

    /// Validates the settings.
    ///
    /// # Errors
    ///
    /// Returns [`SettingsError::Missing`] when the host or port is not set.
    pub fn build(self) -> Result<ServerSettings, SettingsError> {
        Ok(ServerSettings {
            host: self.host.ok_or(SettingsError::Missing("host"))?,
            port: self.port.ok_or(SettingsError::Missing("port"))?,
            max_in_flight: self.max_in_flight.unwrap_or(64),
        })
    }
}
```

## Shared Ownership and Cycles

`Rc` and `Arc` free a value when the last strong reference drops, so a cycle of strong references leaks. Make the owning direction strong and the back-reference `Weak`:

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

/// A tree node that owns its children and refers weakly to its parent.
#[derive(Debug)]
pub struct Node {
    /// Value stored in this node.
    pub value: i32,
    /// Weak back-reference, so a parent and child do not keep each other alive.
    pub parent: RefCell<Weak<Node>>,
    /// Strong references that own the children.
    pub children: RefCell<Vec<Rc<Node>>>,
}

impl Node {
    /// Attaches `child` to `parent`.
    pub fn adopt(parent: &Rc<Self>, child: Rc<Self>) {
        *child.parent.borrow_mut() = Rc::downgrade(parent);
        parent.children.borrow_mut().push(child);
    }
}
```

Making a forward link such as a list's `next` pointer `Weak` does not fix a leak; nothing would own the next node, so it is freed immediately. Use `Arc` and `std::sync::Weak` for the same structure across threads.

## Locks and Lock Ordering

The standard library has no timed lock, so prevent deadlocks by design: when code holds two locks at once, every path must take them in the same order.

```rust
/// Moves `amount` cents between accounts.
///
/// Locks are always taken in ascending account ID order, so two concurrent
/// transfers in opposite directions cannot deadlock.
///
/// # Errors
///
/// Returns [`TransferError`] for a same-account transfer, insufficient funds, or a
/// poisoned lock.
pub fn transfer(from: &Account, to: &Account, amount: i64) -> Result<(), TransferError> {
    if from.id == to.id {
        return Err(TransferError::SameAccount);
    }
    let from_is_first = from.id < to.id;
    let (first, second) = if from_is_first {
        (from, to)
    } else {
        (to, from)
    };
    let mut first_guard = first.balance.lock().map_err(|_| TransferError::Poisoned)?;
    let mut second_guard = second.balance.lock().map_err(|_| TransferError::Poisoned)?;
    let (from_balance, to_balance) = if from_is_first {
        (&mut *first_guard, &mut *second_guard)
    } else {
        (&mut *second_guard, &mut *first_guard)
    };
    if *from_balance < amount {
        return Err(TransferError::InsufficientFunds);
    }
    *from_balance -= amount;
    *to_balance += amount;
    Ok(())
}
```

Rejecting a same-account transfer also prevents locking one mutex twice, which deadlocks or panics. For locks in async code, see the async reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-async.md`).

## Performance

Measure before optimizing: state the bottleneck, the expected improvement, and how you will measure it (Criterion in the testing reference at `${HANDBOOK_ROOT}/skills/rust/references/rust-testing.md`, or a profiler such as `cargo flamegraph`). Common, low-risk wins:

- Borrow instead of cloning; pass `&[T]` and `&str`.
- Preallocate with `Vec::with_capacity` or `String::with_capacity` when the size is known.
- Prefer iterator chains (`filter`, `map`, `sum`, `collect`); they compile to tight loops and avoid intermediate collections.
- Use `HashMap` or `BTreeMap` for repeated lookups instead of scanning a `Vec`.
- Debug builds are unoptimized. Measure with `--release`.

## Naming

- Types and traits: `UpperCamelCase` (`OrderId`, `Inventory`).
- Functions, methods, variables, and modules: `snake_case` (`fetch_on_hand`, `order_id`).
- Constants and statics: `SCREAMING_SNAKE_CASE` (`MAX_BODY_BYTES`).
- Lifetimes: short lowercase (`'a`); type parameters: short `UpperCamelCase`, usually one letter (`T`, `E`).
- Conversions follow the API guidelines: `as_` is cheap and borrowed, `to_` is expensive or owned, `into_` consumes.

## Common Compiler Errors

| Error | Usual cause | Fix |
|---|---|---|
| E0382 use of moved value | A value was moved into a function or variable, then used again | Borrow (`&value`), clone deliberately, or restructure ownership |
| E0499 / E0502 conflicting borrows | A mutable borrow overlaps another borrow | Shorten the borrow with a block, or split the data |
| E0106 missing lifetime specifier | A returned reference could come from more than one input | Add a lifetime that ties the output to the right input |
| E0277 trait bound not satisfied | A generic bound is too weak, such as `PartialOrd` where `Ord` is required | Strengthen the bound or use a method that accepts the weaker trait |
| Future is not `Send` | A non-`Send` value, often a `std` lock guard, is held across `.await` | Drop it before awaiting; see the async reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-async.md`) |

Use `dbg!(expression)` for quick inspection while debugging; remove it before committing. Use `tracing` for diagnostics that stay in the code.
