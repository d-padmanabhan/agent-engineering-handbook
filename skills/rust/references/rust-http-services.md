# Rust HTTP Services

Production defaults for `axum` 0.8 services and `reqwest` 0.13 clients: route syntax, shared state, error responses, request limits, graceful shutdown, and outbound timeouts. The examples compile under `cargo clippy -- -D warnings` and were exercised against a running server.

## Route Syntax (axum 0.8)

`axum` 0.8 uses `{param}` and `{*rest}` for path parameters. The 0.7 forms `:param` and `*rest` panic when the router is built, so a router copied from older examples fails at startup rather than at compile time.

```rust
Router::new()
    .route("/orders/{id}", get(get_order))   // axum 0.8
    // .route("/orders/:id", get(get_order)) // axum 0.7 syntax: panics on 0.8
```

## Router, State, and Limits

Apply limits to every route in one place so new handlers inherit them.

```rust
use std::collections::HashMap;
use std::sync::{Arc, PoisonError, RwLock};
use std::time::Duration;

use axum::extract::{DefaultBodyLimit, MatchedPath, Path, State};
use axum::http::{Request, StatusCode};
use axum::routing::{get, post};
use axum::{Json, Router};
use tower_http::timeout::TimeoutLayer;
use tower_http::trace::{DefaultOnResponse, TraceLayer};
use tracing::Level;

/// Largest accepted request body, in bytes.
pub const MAX_BODY_BYTES: usize = 64 * 1024;

/// Shared application state; clones share the same store.
#[derive(Clone, Default)]
pub struct AppState {
    orders: Arc<RwLock<HashMap<OrderId, Order>>>,
}

impl AppState {
    fn insert(&self, order: Order) {
        // Recovering a poisoned guard is safe here because a single insert cannot leave
        // the map half-updated. The guard is never held across `.await`.
        let mut orders = self.orders.write().unwrap_or_else(PoisonError::into_inner);
        orders.insert(order.id(), order);
    }

    fn get(&self, id: OrderId) -> Option<Order> {
        let orders = self.orders.read().unwrap_or_else(PoisonError::into_inner);
        orders.get(&id).cloned()
    }
}

/// Builds the router with body-size and time limits applied to every route.
pub fn router(state: AppState) -> Router {
    Router::new()
        .route("/healthz", get(health))
        .route("/orders", post(create_order))
        .route("/orders/{id}", get(get_order))
        .with_state(state)
        .layer(DefaultBodyLimit::max(MAX_BODY_BYTES))
        .layer(TimeoutLayer::with_status_code(
            StatusCode::REQUEST_TIMEOUT,
            Duration::from_secs(10),
        ))
        .layer(
            TraceLayer::new_for_http()
                // Record the route template, not the URI, so query strings and IDs stay out of logs.
                .make_span_with(|request: &Request<_>| {
                    let route = request
                        .extensions()
                        .get::<MatchedPath>()
                        .map(MatchedPath::as_str);
                    tracing::info_span!("request", method = %request.method(), route)
                })
                .on_response(DefaultOnResponse::new().level(Level::INFO)),
        )
}
```

- `DefaultBodyLimit::max` bounds what body extractors such as `Json` and `Bytes` will read. `axum` defaults to 2 MB; set the limit to what the API actually accepts. Oversized bodies get `413 Payload Too Large`.
- `TimeoutLayer::with_status_code` bounds handler time. `TimeoutLayer::new` is deprecated in `tower-http` 0.7.
- Do not use `TraceLayer::new_for_http()` unchanged. Its default span records the full URI, including query strings that may carry tokens, and it logs at `debug`, so a service filtered at `info` records nothing. The custom span above records the method and the matched route template (`/orders/{id}`), and `DefaultOnResponse` logs each response at `info` with its status and latency.
- Layers added later wrap earlier ones, so `TraceLayer` here also records requests that time out or exceed the body limit.
- `State` needs `Clone`. Share mutable data through `Arc` and a lock, or move it into a dedicated task that owns it.

## Handlers and Validation

Deserialize into a request type, validate it into a domain type, then act. Extractors reject malformed input before the handler runs: a path segment that is not a UUID returns 400, and a body that is not valid JSON for the type returns 4xx.

```rust
async fn health() -> StatusCode {
    StatusCode::OK
}

async fn create_order(
    State(state): State<AppState>,
    Json(request): Json<CreateOrder>,
) -> Result<(StatusCode, Json<Order>), OrderError> {
    let order = request.validate()?;
    state.insert(order.clone());
    Ok((StatusCode::CREATED, Json(order)))
}

#[tracing::instrument(skip_all, fields(order_id = %id))]
async fn get_order(
    State(state): State<AppState>,
    Path(id): Path<OrderId>,
) -> Result<Json<Order>, OrderError> {
    state.get(id).map(Json).ok_or(OrderError::NotFound(id))
}
```

`CreateOrder::validate` and the `OrderId` newtype are in the Rust patterns reference (`${HANDBOOK_ROOT}/skills/rust/references/rust-patterns.md`). `#[serde(transparent)]` on `OrderId` lets `Path<OrderId>` parse the UUID directly.

## Error Responses

Map each error to a status code in one `IntoResponse` implementation. Return client errors with a safe message, and log server errors with their source chain while returning a generic body.

```rust
use axum::response::{IntoResponse, Response};

impl IntoResponse for OrderError {
    fn into_response(self) -> Response {
        let status = match &self {
            Self::NotFound(_) => StatusCode::NOT_FOUND,
            Self::InvalidInput(_) => StatusCode::BAD_REQUEST,
            Self::Storage(_) => StatusCode::INTERNAL_SERVER_ERROR,
        };
        if status.is_server_error() {
            // Log the cause server-side; the response body only carries the generic message.
            tracing::error!(error = ?anyhow::Error::from(self), "request failed");
            return (
                status,
                Json(serde_json::json!({ "error": "internal error" })),
            )
                .into_response();
        }
        (
            status,
            Json(serde_json::json!({ "error": self.to_string() })),
        )
            .into_response()
    }
}
```

Formatting `anyhow::Error` with `?` prints the whole cause chain, so the log keeps the underlying `std::io::Error` while the client sees only `internal error`. Never put database errors, file paths, or stack traces in a response body.

## Graceful Shutdown

Stop accepting connections on SIGTERM or Ctrl-C and let in-flight requests finish. Set the orchestrator's termination grace period longer than the request timeout.

```rust
/// Serves `app` until Ctrl-C or SIGTERM, then stops accepting and drains in-flight requests.
///
/// # Errors
///
/// Returns an error when accepting connections fails.
pub async fn serve(listener: tokio::net::TcpListener, app: Router) -> std::io::Result<()> {
    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await
}

async fn shutdown_signal() {
    let ctrl_c = async {
        if let Err(error) = tokio::signal::ctrl_c().await {
            tracing::error!(%error, "cannot listen for Ctrl-C");
            std::future::pending::<()>().await;
        }
    };

    #[cfg(unix)]
    let terminate = async {
        match tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()) {
            Ok(mut signal) => {
                signal.recv().await;
            }
            Err(error) => {
                tracing::error!(%error, "cannot listen for SIGTERM");
                std::future::pending::<()>().await;
            }
        }
    };

    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();

    tokio::select! {
        () = ctrl_c => {},
        () = terminate => {},
    }
    tracing::info!("shutdown signal received");
}
```

A failed signal registration waits forever instead of returning, so it cannot trigger an immediate shutdown.

## Entry Point

```rust
use acme_orders::{http, telemetry};
use anyhow::Context;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    telemetry::init().map_err(|error| anyhow::anyhow!(error))?;

    // Default to loopback; containers set BIND_ADDR=0.0.0.0:8080 explicitly.
    let addr = std::env::var("BIND_ADDR").unwrap_or_else(|_| "127.0.0.1:8080".to_owned());
    let listener = tokio::net::TcpListener::bind(&addr)
        .await
        .with_context(|| format!("binding {addr}"))?;
    tracing::info!(%addr, "listening");

    http::serve(listener, http::router(http::AppState::default())).await?;
    Ok(())
}
```

Return `anyhow::Result` from `main` instead of calling `unwrap`, so startup failures print a message with context and exit non-zero.

## Health Probes

- **Liveness** (`/healthz`): the process is running. Do not check dependencies here; a database outage should not restart every replica.
- **Readiness**: the instance can serve traffic. Check only the dependencies a request needs, with short timeouts.

## Outbound Requests

Build one `reqwest::Client` at startup and clone it; clones share the connection pool. Set a connect timeout, a total timeout, a redirect limit, and a response size limit.

```rust
use std::time::Duration;

use anyhow::{Context, bail};

/// Builds the shared HTTP client for upstream calls.
///
/// Build one client at startup and clone it; clones share the connection pool.
///
/// # Errors
///
/// Returns an error when the TLS backend cannot be initialized.
pub fn build_client() -> reqwest::Result<reqwest::Client> {
    reqwest::Client::builder()
        .connect_timeout(Duration::from_secs(2))
        .timeout(Duration::from_secs(10))
        .redirect(reqwest::redirect::Policy::limited(3))
        .build()
}

/// Builds the inventory URL for `sku` under `base`, which must end with `/`.
///
/// # Errors
///
/// Returns an error when `sku` is not 1 to 64 ASCII letters, digits, or hyphens.
pub fn inventory_url(base: &reqwest::Url, sku: &str) -> anyhow::Result<reqwest::Url> {
    // Validate before building the URL so a value like "../admin" cannot change the path.
    let valid = !sku.is_empty()
        && sku.len() <= 64
        && sku
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || byte == b'-');
    if !valid {
        bail!("invalid SKU");
    }
    base.join(&format!("inventory/{sku}"))
        .context("building inventory URL")
}

/// Largest inventory response body accepted, in bytes.
pub const MAX_RESPONSE_BYTES: usize = 16 * 1024;

/// Reads at most `limit` bytes from `response`.
///
/// # Errors
///
/// Returns an error when the body exceeds `limit` or reading it fails.
pub async fn read_limited(
    mut response: reqwest::Response,
    limit: usize,
) -> anyhow::Result<Vec<u8>> {
    // Content-Length rejects honest oversized responses early; the loop enforces the
    // limit for chunked or mislabeled bodies.
    if response
        .content_length()
        .is_some_and(|length| length > limit as u64)
    {
        bail!("response body exceeds {limit} bytes");
    }
    let mut body = Vec::new();
    while let Some(chunk) = response.chunk().await? {
        if body.len() + chunk.len() > limit {
            bail!("response body exceeds {limit} bytes");
        }
        body.extend_from_slice(&chunk);
    }
    Ok(body)
}

/// Fetches the units on hand for `sku` from the inventory service at `base`.
///
/// # Errors
///
/// Returns an error when `sku` is invalid, the request fails or returns a
/// non-success status, or the body exceeds [`MAX_RESPONSE_BYTES`].
pub async fn fetch_on_hand(
    client: &reqwest::Client,
    base: &reqwest::Url,
    sku: &str,
) -> anyhow::Result<u32> {
    let response = client
        .get(inventory_url(base, sku)?)
        .send()
        .await?
        .error_for_status()?;
    let body = read_limited(response, MAX_RESPONSE_BYTES).await?;
    serde_json::from_slice(&body).context("parsing inventory response")
}
```

`Response::json` and `Response::bytes` read the whole body into memory before parsing, and the timeout bounds only time, not size. Read through a size limit first. Tests against a local `axum` server confirmed that both an oversized response with `Content-Length` and a streamed response without it are rejected.

`Url::join` replaces the last path segment unless the base ends with `/`. With a base of `https://inventory.acme.com/api`, the result is `https://inventory.acme.com/inventory/widget-1`, not `.../api/inventory/widget-1`. Configure base URLs with a trailing slash and keep the URL builder a pure function so it can be unit tested.

When user input selects the destination host, also apply the egress rules in the security rule (`${HANDBOOK_ROOT}/rules/310-security.mdc`): an allow list of hosts, and rejection of private, loopback, link-local, and metadata addresses.
