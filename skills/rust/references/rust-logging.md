# Rust Logging and Telemetry

Structured logging with `tracing` 0.1 and `tracing-subscriber` 0.3, and keeping secrets out of logs. Cross-language event schemas, sampling, metrics, and alerting are owned by the observability skill (`${HANDBOOK_ROOT}/skills/observability/SKILL.md`).

## Subscriber Setup

Install one global subscriber in the binary, never in a library. Emit JSON in services and let `RUST_LOG` control filtering.

```rust
use tracing_subscriber::EnvFilter;

/// Installs a JSON `tracing` subscriber filtered by `RUST_LOG`, defaulting to `info`.
///
/// # Errors
///
/// Returns an error when a global subscriber is already installed.
pub fn init() -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    tracing_subscriber::fmt().json().with_env_filter(filter).try_init()
}
```

The `json` and `env-filter` features of `tracing-subscriber` are required. Libraries depend only on `tracing` and emit events; the application decides where they go.

## Events and Spans

- Use fields, not formatted messages: `tracing::info!(%addr, "listening")`, not `info!("listening on {addr}")`. Fields stay queryable; the message stays a stable search key.
- `%value` records with `Display`; `?value` records with `Debug`.
- Use `#[tracing::instrument]` to open a span per operation. Start with `skip_all` and add the fields you want, so large or sensitive arguments are not recorded by accident:

  ```rust
  #[tracing::instrument(skip_all, fields(order_id = %id))]
  async fn get_order(
      State(state): State<AppState>,
      Path(id): Path<OrderId>,
  ) -> Result<Json<Order>, OrderError> {
      state.get(id).map(Json).ok_or(OrderError::NotFound(id))
  }
  ```

- Log an error once, where it is handled, with its cause chain: `tracing::error!(error = ?anyhow_error, "request failed")`. Logging at every `?` produces duplicate events.
- `tower_http::trace::TraceLayer` records one span per HTTP request. Its default span is created at `debug` and records the full URI, so with the `info` filter above it logs nothing, and at `debug` it can log query-string tokens. Configure an `info` span that records the matched route template instead; see the HTTP services reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-http-services.md`).

For OpenTelemetry export, add the `tracing-opentelemetry` layer to the same registry and configure the exporter from the [OpenTelemetry Rust documentation](https://opentelemetry.io/docs/languages/rust/). Keep the versions of `opentelemetry`, `opentelemetry_sdk`, and `tracing-opentelemetry` aligned as their release notes specify.

## Secrets

`#[derive(Debug)]` prints every field. A struct holding a token, password, or API key leaks it the first time it is logged with `?` or printed in a panic message. Wrap secrets in a type whose `Debug` is redacted and which implements neither `Display` nor `Serialize`:

```rust
use std::fmt;

/// An API key that never appears in `Debug` output, logs, or serialized data.
///
/// It deliberately implements neither `Display` nor `Serialize`.
#[derive(Clone)]
pub struct ApiKey(String);

impl ApiKey {
    /// Wraps a key read from the secret store.
    #[must_use]
    pub fn new(value: String) -> Self {
        Self(value)
    }

    /// Returns the raw key for the one call that must send it.
    #[must_use]
    pub fn expose(&self) -> &str {
        &self.0
    }
}

impl fmt::Debug for ApiKey {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("ApiKey(REDACTED)")
    }
}
```

Because a derived `Debug` on a containing struct calls the field's own `Debug`, the key stays redacted when the whole configuration is logged. Without a `Serialize` implementation, deriving `Serialize` on a struct that contains it fails to compile instead of leaking. The `secrecy` crate provides the same pattern with zeroization on drop.

Never interpolate a secret into a message or error string: `format!("auth failed for {}", key.expose())` defeats the wrapper.
