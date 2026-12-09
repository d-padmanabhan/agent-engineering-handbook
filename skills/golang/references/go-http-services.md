# Go HTTP services

Production HTTP servers and clients. Full policy: `210-go.mdc` (HTTP Client Hardening, inbound server sections).

## Inbound server (required shape)

Do not call `http.ListenAndServe(addr, handler)` directly in production.

```go
srv := &http.Server{
    Addr:              ":8080",
    Handler:           router,
    ReadHeaderTimeout: 5 * time.Second,
    ReadTimeout:       15 * time.Second,
    WriteTimeout:      30 * time.Second,
    IdleTimeout:       60 * time.Second,
    MaxHeaderBytes:    1 << 20,
}
```

### Request bodies (JSON APIs)

```go
r.Body = http.MaxBytesReader(w, r.Body, 1<<20)
defer r.Body.Close()

dec := json.NewDecoder(r.Body)
dec.DisallowUnknownFields()
if err := dec.Decode(&req); err != nil { /* 400 */ }
```

## Outbound clients

Construct explicit `*http.Client` with timeouts and tuned `Transport`. Do not use `http.Get`, `http.Post`, or `http.DefaultClient` in production paths.

Bound response reads before `io.ReadAll` (or use `io.Copy` with `MaxBytesReader`). Cap `Retry-After` and server-derived backoff delays.

## Graceful shutdown (K8s / systemd)

Use `signal.NotifyContext` and `Server.Shutdown` so in-flight requests can finish during rollouts.

```go
ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
defer stop()

errCh := make(chan error, 1)
go func() {
    err := srv.ListenAndServe()
    if err != nil && !errors.Is(err, http.ErrServerClosed) {
        errCh <- err
    }
}()

select {
case <-ctx.Done():
    shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
    defer cancel()
    _ = srv.Shutdown(shutdownCtx)
case err := <-errCh:
    return fmt.Errorf("listen: %w", err)
}
```

Align `terminationGracePeriodSeconds` and load balancer deregistration with your shutdown timeout.

## Health and readiness

- **Liveness** - process up; cheap handler (no dependency checks that can flake).
- **Readiness** - ready for traffic; check DB/cache only if the platform uses it for routing.

Register on the same mux as the app (e.g. `/healthz`, `/readyz`) following the repository's convention.

## Middleware

Compose logging, request IDs, auth, and metrics on `http.Handler` chains. Prefer passing `*slog.Logger` and dependencies into handler structs (see `go-patterns.md`).

## Semgrep / review

The Go rule (`210-go.mdc`) provides a recommended Semgrep configuration and a sample pre-commit hook for several of these hardening rules. They run only in repositories that install them. When they are absent, review body limits and default client usage manually; `golangci-lint` alone does not catch them.

## Checklist

- [ ] Explicit `http.Server` timeouts
- [ ] Bounded request bodies + `DisallowUnknownFields` for public JSON
- [ ] Explicit `http.Client` with timeouts for outbound calls
- [ ] Graceful shutdown on SIGTERM
- [ ] Liveness/readiness endpoints if deploying to K8s
- [ ] No exported mutable policy registries; config via constructors
