# Rust Testing

Unit, integration, async, and benchmark patterns. The examples pass `cargo test` and `cargo clippy --all-targets -- -D warnings`.

## Unit Tests

Keep unit tests next to the code in a `#[cfg(test)]` module. Test behavior and boundaries, including the failure cases.

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_out_of_range_quantities() {
        for quantity in [0, 1001] {
            let request = CreateOrder {
                email: "buyer@acme.com".to_owned(),
                quantity,
            };
            assert!(matches!(
                request.validate(),
                Err(OrderError::InvalidInput("quantity"))
            ));
        }
    }
}
```

- Use `matches!` to assert on an error variant. `assert_eq!` on a `Result` requires `PartialEq` for the error type, which errors that wrap `std::io::Error` or driver errors cannot implement.
- Loop over a small array of inputs for table-style cases; name the test after the behavior, not the function.
- Reserve `#[should_panic]` for code whose contract is to panic, such as an invariant check. Fallible operations return `Result` and are tested with `matches!`.

## Fakes and Mocks

Put external dependencies behind a trait and accept `&impl Trait` (or a generic) so tests can substitute an implementation.

```rust
/// Source of inventory counts.
#[cfg_attr(test, mockall::automock)]
pub trait Inventory {
    /// Returns the units on hand for `sku`.
    ///
    /// # Errors
    ///
    /// Returns [`OrderError::Storage`] when the count cannot be read.
    fn on_hand(&self, sku: &str) -> Result<u32, OrderError>;
}

/// Reports whether `inventory` can fulfil `quantity` units of `sku`.
///
/// # Errors
///
/// Propagates errors from [`Inventory::on_hand`].
pub fn can_fulfil(
    inventory: &impl Inventory,
    sku: &str,
    quantity: u32,
) -> Result<bool, OrderError> {
    Ok(inventory.on_hand(sku)? >= quantity)
}
```

Prefer a small hand-written fake when the behavior is simple:

```rust
struct FakeInventory(HashMap<&'static str, u32>);

impl Inventory for FakeInventory {
    fn on_hand(&self, sku: &str) -> Result<u32, OrderError> {
        Ok(self.0.get(sku).copied().unwrap_or(0))
    }
}

#[test]
fn fake_inventory_reports_shortfall() {
    let inventory = FakeInventory(HashMap::from([("widget-1", 3)]));
    assert!(can_fulfil(&inventory, "widget-1", 3).unwrap());
    assert!(!can_fulfil(&inventory, "widget-1", 4).unwrap());
}
```

Use `mockall` when the test must assert on calls or inject a failure:

```rust
#[test]
fn mock_inventory_propagates_storage_errors() {
    let mut inventory = MockInventory::new();
    inventory
        .expect_on_hand()
        .withf(|sku| sku == "widget-1")
        .times(1)
        .returning(|_| Err(OrderError::Storage(std::io::Error::other("disk offline"))));
    assert!(matches!(
        can_fulfil(&inventory, "widget-1", 1),
        Err(OrderError::Storage(_))
    ));
}
```

`#[cfg_attr(test, mockall::automock)]` generates `MockInventory` only for unit tests, with `mockall` as a dev-dependency. Integration tests under `tests/` compile the library without `cfg(test)`, so they use fakes instead.

## Async Tests

Use `#[tokio::test]`. Make each test deterministic: control inputs, avoid real clocks where possible, and assert on outcomes rather than timing.

```rust
#[tokio::test]
async fn deadline_fails_slow_operations() {
    let slow = async {
        tokio::time::sleep(Duration::from_secs(5)).await;
        Ok(())
    };
    assert!(
        with_deadline(Duration::from_millis(10), slow)
            .await
            .is_err()
    );
}
```

For time-dependent logic, `tokio::time::pause()` (with the `test-util` feature) advances virtual time instead of sleeping.

## HTTP Integration Tests

Drive the real router with `tower::ServiceExt::oneshot`. The test exercises every layer (body limits, timeouts, error mapping) without opening a socket.

```rust
use acme_orders::http::{AppState, MAX_BODY_BYTES, router};
use axum::body::Body;
use axum::http::{Request, StatusCode, header};
use http_body_util::BodyExt;
use tower::ServiceExt;

fn json_post(uri: &str, body: String) -> Request<Body> {
    Request::post(uri)
        .header(header::CONTENT_TYPE, "application/json")
        .body(Body::from(body))
        .unwrap()
}

#[tokio::test]
async fn created_order_can_be_read_back() {
    let app = router(AppState::default());
    let body = r#"{"email":"buyer@acme.com","quantity":2}"#.to_owned();
    let response = app
        .clone()
        .oneshot(json_post("/orders", body))
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::CREATED);

    let bytes = response.into_body().collect().await.unwrap().to_bytes();
    let order: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    let uri = format!("/orders/{}", order["id"].as_str().unwrap());
    let response = app
        .oneshot(Request::get(uri).body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::OK);
}

#[tokio::test]
async fn oversized_body_is_rejected() {
    let padding = "x".repeat(MAX_BODY_BYTES);
    let body = format!(r#"{{"email":"{padding}@acme.com","quantity":1}}"#);
    let response = router(AppState::default())
        .oneshot(json_post("/orders", body))
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::PAYLOAD_TOO_LARGE);
}
```

Dev-dependencies: `tower` with the `util` feature and `http-body-util`.

## Benchmarks

Use Criterion with a `[[bench]]` entry and `harness = false` in `Cargo.toml`; the entry's `name` must match the file, so `name = "normalize"` builds `benches/normalize.rs`. Use `std::hint::black_box` to keep the optimizer from removing the measured work. Criterion's changelog asks users to switch from `criterion::black_box` to the standard library version.

```rust
use std::hint::black_box;

use acme_orders::model::normalize_email;
use criterion::{Criterion, criterion_group, criterion_main};

fn bench_normalize(c: &mut Criterion) {
    c.bench_function("normalize_email", |b| {
        b.iter(|| normalize_email(black_box("  Buyer@ACME.com ")));
    });
}

criterion_group!(benches, bench_normalize);
criterion_main!(benches);
```

Benchmark only with a hypothesis and a baseline, and compare runs on the same machine. `cargo bench` uses the `bench` profile, which inherits from `release`.

## Unsafe Code

Run tests that exercise `unsafe` under [Miri](https://github.com/rust-lang/miri), which detects undefined behavior such as out-of-bounds access, use after free, and invalid aliasing:

```bash
rustup +nightly component add miri
cargo +nightly miri test
```

Miri requires a nightly toolchain and does not support most foreign function calls, so keep `unsafe` in small modules whose tests avoid FFI.

## Other Tools

- [cargo-nextest](https://nexte.st/) runs tests in parallel processes with clearer failure output; adopt it when the repository already uses it.
- Property-based tests (`proptest`) suit parsers, encoders, and invariants over wide input ranges.
- Doctests are covered in the documentation reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-documentation.md`).
