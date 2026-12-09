# Rust Async and Concurrency

Patterns for Tokio services: bounded concurrency, deadlines, cancellation, blocking work, and shared state. The examples compile with `tokio` 1.54 and `tokio-util` 0.7 under `cargo clippy -- -D warnings`.

## Runtime

Use `#[tokio::main]` in the binary and keep runtime construction out of libraries. Libraries expose `async fn` and let the caller choose the runtime.

```rust
#[tokio::main]
async fn main() -> anyhow::Result<()> {
    // Wire configuration and dependencies, then run the service.
    Ok(())
}
```

Configure worker threads only when measurements show the default (one per CPU core) is wrong for the workload.

## Bounded Concurrency

Never spawn one task per input item without a limit. Keep at most `limit` tasks in a `JoinSet`, and when it is full, wait for one to finish before starting the next. Collecting results while scheduling means the first failure stops new work instead of surfacing only after every task has started.

```rust
use anyhow::ensure;
use tokio::task::JoinSet;

/// Runs `fetch` for every ID with at most `limit` calls in flight.
///
/// Results arrive in completion order. The first failure stops scheduling, and
/// returning early drops the [`JoinSet`], which aborts the tasks still running.
///
/// # Errors
///
/// Returns an error when `limit` is zero, when a fetch fails, or when a task panics.
pub async fn fetch_all<F, Fut, T>(ids: Vec<u64>, limit: usize, fetch: F) -> anyhow::Result<Vec<T>>
where
    F: Fn(u64) -> Fut,
    Fut: Future<Output = anyhow::Result<T>> + Send + 'static,
    T: Send + 'static,
{
    ensure!(limit > 0, "concurrency limit must be at least 1");
    let mut tasks = JoinSet::new();
    let mut results = Vec::with_capacity(ids.len());
    for id in ids {
        if tasks.len() >= limit {
            // Wait for a running task to finish before starting another, so a failure
            // is seen while scheduling instead of after every task has started.
            if let Some(joined) = tasks.join_next().await {
                results.push(joined??);
            }
        }
        tasks.spawn(fetch(id));
    }
    while let Some(joined) = tasks.join_next().await {
        results.push(joined??);
    }
    Ok(results)
}
```

- Reject a zero limit up front: with no capacity, nothing can ever run, and a semaphore with zero permits waits forever.
- `joined??` unwraps two layers: the `JoinError` from a panicked or aborted task, then the task's own `Result`.
- Use a shared `tokio::sync::Semaphore` instead when the limit spans independent callers, such as a cap on concurrent requests to one upstream across all handlers. When the work does not need separate tasks, `futures::stream::iter(ids).map(fetch).buffer_unordered(limit)` bounds concurrency on the current task; `try_buffer_unordered` with `try_collect` stops at the first error.

## Deadlines

Every network call, lock wait, and queue receive that can stall needs a deadline. Wrap the operation rather than relying on a caller to remember.

```rust
use std::time::Duration;

use anyhow::Context;

/// Awaits `operation`, failing if it does not finish within `deadline`.
///
/// # Errors
///
/// Returns an error when the deadline passes or `operation` fails.
pub async fn with_deadline<T>(
    deadline: Duration,
    operation: impl Future<Output = anyhow::Result<T>>,
) -> anyhow::Result<T> {
    tokio::time::timeout(deadline, operation)
        .await
        .with_context(|| format!("operation exceeded {deadline:?}"))?
}
```

When the deadline passes, `timeout` drops the inner future. Code inside it must tolerate being stopped at any `.await`.

## Cancellation and `select!`

`tokio::select!` drops every branch that loses the race. Use it only with futures that are cancel safe, meaning dropping them loses no data. `mpsc::Receiver::recv`, `CancellationToken::cancelled`, and `tokio::time::sleep` are cancel safe; reading into a partially filled buffer usually is not. Tokio documents cancel safety per method.

Use `tokio_util::sync::CancellationToken` to stop workers on shutdown:

```rust
use std::sync::{Arc, Mutex, PoisonError};

use tokio::sync::mpsc;
use tokio_util::sync::CancellationToken;

/// Records job IDs until the channel closes or `shutdown` is cancelled.
///
/// `mpsc::Receiver::recv` is cancel safe, so losing the `select!` race never drops a job.
pub async fn run_worker(
    mut jobs: mpsc::Receiver<u64>,
    shutdown: CancellationToken,
    processed: Arc<Mutex<Vec<u64>>>,
) {
    loop {
        tokio::select! {
            () = shutdown.cancelled() => break,
            job = jobs.recv() => match job {
                Some(id) => record(&processed, id),
                None => break,
            },
        }
    }
}

fn record(processed: &Mutex<Vec<u64>>, id: u64) {
    // A std Mutex suits short synchronous sections; the guard is dropped before any `.await`.
    let mut guard = processed.lock().unwrap_or_else(PoisonError::into_inner);
    guard.push(id);
}
```

Keep the `JoinHandle` of every long-lived task and await it during shutdown. A detached task that panics or hangs is invisible.

## Blocking Work

CPU-heavy work and blocking calls (file I/O through `std::fs`, synchronous database drivers, compression, password hashing) stall a Tokio worker thread and every task scheduled on it. Move them to the blocking pool:

```rust
/// Sums `data` on the blocking thread pool so CPU work does not stall async workers.
///
/// # Errors
///
/// Returns an error when the blocking task panics.
pub async fn checksum(data: Vec<u8>) -> anyhow::Result<u64> {
    let sum =
        tokio::task::spawn_blocking(move || data.iter().map(|&byte| u64::from(byte)).sum()).await?;
    Ok(sum)
}
```

Never call `std::thread::sleep` or `block_on` inside async code.

## Shared State and Locks

- Use `std::sync::Mutex` or `RwLock` for short, synchronous critical sections. Tokio's own guidance prefers them when the guard is never held across `.await`.
- Use `tokio::sync::Mutex` only when the guard must live across an `.await`, such as serializing access to a connection.
- Prefer message passing (`mpsc`) or ownership by a single task when many callers contend for the same state.
- Acquire multiple locks in one documented order everywhere. The standard library has no lock timeout, so prevent deadlocks by design rather than by retrying.
- Recover a poisoned guard with `PoisonError::into_inner` only when the protected data cannot be left half-updated. Otherwise propagate the poisoning as an error.

Holding a `std` guard across `.await` inside `tokio::spawn` does not compile, which is the compiler catching a real bug:

```rust
// BAD: the guard is held across `.await`.
let task = tokio::spawn({
    let counter = Arc::clone(&counter);
    async move {
        let mut guard = counter.lock().unwrap_or_else(PoisonError::into_inner);
        *guard += 1;
        save(*guard).await; // error: future cannot be sent between threads safely
    }
});
```

Copy the value out and drop the guard before awaiting:

```rust
// GOOD: the guard is dropped before `.await`.
let value = {
    let mut guard = counter.lock().unwrap_or_else(PoisonError::into_inner);
    *guard += 1;
    *guard
};
save(value).await;
```

## Async Traits

`async fn` in traits is stable, but a trait with an `async fn` is not dyn compatible (object safe). Use generics (`impl Trait` or `T: Trait`) for static dispatch. Use the `async-trait` crate or a boxed-future method only when `dyn Trait` is required.
