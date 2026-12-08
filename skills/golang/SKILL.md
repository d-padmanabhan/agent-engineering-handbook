---
name: golang
description: Idiomatic, secure, production Go — modules, testing, concurrency, HTTP services, slog/OTel, AWS/CLI patterns. Use for .go files, go.mod, go.sum, Makefile, .golangci.yml, or Go APIs, CLIs, Lambdas, and K8s services.
---

# Go Engineering

Go portions derived from handbook `go-rust-systems`, restructured for agent workflow (Go only).

## Authority (read in this order)

1. **This repo** — `Makefile` / `justfile`, `.golangci.yml`, `.github/workflows/*`, existing `cmd/` layout, error types, test helpers.
2. **Go rule** — `.cursor/rules/210-go.mdc` if present; else `${HANDBOOK_ROOT}/rules/210-go.mdc` when the Agent Engineering Handbook is installed (`~/.cursor/agent-engineering-handbook`).
3. **This skill** — fast path, verification, pointers to `references/`.
4. **Team overlay** — For IAM/IdSec Go (`iam-sdk`, `iam-integrations-go`, Okta adapters), also follow `idsec-foundation-repos` when installed.

Use **relative** links under `references/` in this skill tree. Do not assume `HANDBOOK_ROOT` unless the handbook is on the machine.

## Agent fast path

### Before writing

- Find the nearest similar package and mirror naming, constructors, errors, and tests.
- Prefer `cmd/<app>/main.go` for wiring; `internal/` for private code; exported libraries only in `pkg/` when the repo already uses that layout.
- `context.Context` as the first parameter for I/O and request-scoped work.
- Accept interfaces at API boundaries; return concrete types unless the repo does otherwise.

### Generation contract (non‑negotiable for new code)

1. Wiring at the composition root; no hidden globals for `*http.Client`, DB, or loggers.
2. Errors with `%w`; classify with `errors.Is` / `errors.As`; no panic for normal failures.
3. No side-effectful `init()` (network, disk, secrets). Test helpers only in `*_test.go`.
4. Table-driven tests; race-safe code must pass `go test -race ./...`.
5. Production HTTP: see `references/go-http-services.md` (not `http.ListenAndServe` without timeouts).

### Before claiming done

Run the repo’s CI script if it exists; otherwise:

```bash
gofmt -s -w .
go mod tidy && go mod verify
go vet ./...
golangci-lint run
go test -race -cover ./...
govulncheck ./...
go install github.com/go-simpler/sloglint/cmd/sloglint@latest
sloglint -no-mixed-args -static-msg ./...
```

Pin Go toolchain and module versions per repo policy; for upgrades see handbook `skills/core-engineering/references/dependency-and-toolchain-currency.md` when available.

### Task → reference map

| Task | Read |
|------|------|
| Proverbs, naming, layout, dependencies | `references/go-idioms.md` |
| Context, errgroup, channels, interfaces, HTTP handlers | `references/go-patterns.md` |
| Table tests, fuzz, mocks, benchmarks | `references/go-testing.md` |
| Servers, hardening, graceful shutdown, probes | `references/go-http-services.md` |
| slog, OTel, backends | `references/go-logging.md` |
| Profiles, Delve, pprof | `references/go-troubleshooting.md` |
| Optimize only with evidence | `references/go-performance.md` |
| AWS SDK v2, Lambda | `references/go-aws-integration.md` |
| cobra / urfave/cli | `references/go-cli-development.md` |
| Generics | `references/go-generics.md` |
| Binaries, Docker, CI, Air | `references/go-deployment.md` |
| Design patterns | `references/go-design-patterns.md` |
| Cross-cutting telemetry policy | handbook `observability` skill when installed |

## Essential commands

```bash
go mod init <module>
go mod tidy
go test -race ./...
go test -cover ./...
go test -bench=. -benchmem ./...
golangci-lint run
govulncheck ./...
```

### golangci-lint

Pin linter version and commit `.golangci.yml`. For full CI logs:

```yaml
issues:
  max-issues-per-linter: 0
  max-same-issues: 0
```

Do not use letter grades or `/100` scores as merge gates. Go Report Card is retired; do not weaken lint to chase advisory scores.

## Core patterns (short)

### Errors

```go
var ErrNotFound = errors.New("not found")

if err != nil {
    return fmt.Errorf("process user %s: %w", id, err)
}
if errors.Is(err, ErrNotFound) { /* ... */ }

var ve *ValidationError
if errors.As(err, &ve) { /* ... */ }

// Multiple errors: errors.Join(err1, err2)
```

### Concurrency

Pass `ctx` into I/O. For parallel work with first-failure cancellation, use `errgroup`:

```go
import "golang.org/x/sync/errgroup"

func processAll(ctx context.Context, files []string) error {
    g, ctx := errgroup.WithContext(ctx)
    g.SetLimit(10)
    for _, f := range files {
        f := f
        g.Go(func() error { return processFile(ctx, f) })
    }
    return g.Wait()
}
```

Channels orchestrate; mutexes protect shared mutable state. See `references/go-patterns.md` for worker pools and backpressure.

### Control flow

Prefer `switch` for multi-way dispatch on one value; keep `if` for errors and two-branch logic. Do not rewrite `errors.Is` / `errors.As` chains into `switch` for style alone.

### Modern stdlib (when repo Go version allows)

Prefer `slices` and `maps` for common slice/map operations; `cmp` / `cmp.Diff` or `go-cmp` for test comparisons when the repo already uses them.

### Documentation

Exported symbols need doc comments starting with the symbol name. Document errors, blocking, concurrency safety, and lifecycle when callers depend on them.

## Logging default

**Default:** `log/slog` with JSON handler; use `*Context` methods when a `context` is available. Details: `references/go-logging.md`. Firm-wide redaction and pipelines: observability skill.

## HTTP / production services

All inbound/outbound HTTP hardening and graceful shutdown: **`references/go-http-services.md`**. Mirror any new hardening rule in `210-go.mdc` if you maintain the handbook (parity workflow).

## Maintain parity with handbook (optional)

If you contribute back to `agent-engineering-handbook`:

1. Add policy to `rules/210-go.mdc`.
2. Add detection (semgrep/pre-commit) there.
3. Summarize in `skills/golang/SKILL.md`.
4. Update an example under `skills/golang/references/`.