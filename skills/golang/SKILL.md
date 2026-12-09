---
name: golang
description: Idiomatic, secure, production Go covering modules, testing, concurrency, HTTP services, slog and OpenTelemetry, and AWS and CLI patterns. Use for .go files, go.mod, go.sum, Makefile, .golangci.yml, or Go APIs, CLIs, Lambdas, and Kubernetes services.
---

# Go Engineering

Mandatory Go policy is owned by the Go rule (`${HANDBOOK_ROOT}/rules/210-go.mdc`). This skill owns the agent workflow, verification, and references.

## Authority (read in this order)

1. **This repository** - `Makefile` or `justfile`, `.golangci.yml`, `.github/workflows/*`, existing `cmd/` layout, error types, and test helpers.
2. **Go rule** - `${HANDBOOK_ROOT}/rules/210-go.mdc`.
3. **This skill** - fast path, verification, and the references below.

## Agent fast path

### Before writing

- Find the nearest similar package and mirror naming, constructors, errors, and tests.
- Prefer `cmd/<app>/main.go` for wiring; `internal/` for private code; exported libraries only in `pkg/` when the repo already uses that layout.
- `context.Context` as the first parameter for I/O and request-scoped work.
- Accept interfaces at API boundaries; return concrete types unless the repo does otherwise.

### Generation contract (non-negotiable for new code)

1. Wiring at the composition root; no hidden globals for `*http.Client`, DB, or loggers.
2. Errors with `%w`; classify with `errors.Is` / `errors.As`; no panic for normal failures.
3. No side-effectful `init()` (network, disk, secrets). Test helpers only in `*_test.go`.
4. Table-driven tests; race-safe code must pass `go test -race ./...`.
5. Production HTTP: follow [Go HTTP services](references/go-http-services.md); never call `http.ListenAndServe` without server timeouts.

### Before claiming done

Run the repository's CI script or make target if one exists. Otherwise, run checks that cover the packages you changed, in check mode so unrelated files are not rewritten:

```bash
gofmt -s -l .                  # list unformatted files; fix only the ones you changed
go mod tidy -diff              # Go 1.23+; report needed go.mod changes without writing
go vet ./...
golangci-lint run
go test -race -cover ./<changed-packages>/...
govulncheck ./...
sloglint -no-mixed-args -static-msg ./...   # pinned in the repository's tool set, for example sloglint@v0.12.0
```

Pin Go toolchain, module, and tool versions per repository policy. For upgrades, follow the dependency and toolchain currency workflow (`${HANDBOOK_ROOT}/skills/core-engineering/references/dependency-and-toolchain-currency.md`).

### Task to reference map

| Task | Read |
|------|------|
| Proverbs, naming, layout, dependencies | [Go idioms](references/go-idioms.md) |
| Context, errgroup, channels, interfaces, HTTP handlers | [Go patterns](references/go-patterns.md) |
| Table tests, fuzz, mocks, benchmarks | [Go testing](references/go-testing.md) |
| Servers, hardening, graceful shutdown, probes | [Go HTTP services](references/go-http-services.md) |
| slog, OpenTelemetry, logging backends | [Go logging](references/go-logging.md) |
| Profiles, Delve, pprof | [Go troubleshooting](references/go-troubleshooting.md) |
| Optimize only with evidence | [Go performance](references/go-performance.md) |
| AWS SDK v2, Lambda | [Go AWS integration](references/go-aws-integration.md) |
| cobra, urfave/cli | [Go CLI development](references/go-cli-development.md) |
| Generics | [Go generics](references/go-generics.md) |
| Binaries, Docker, CI, Air | [Go deployment](references/go-deployment.md) |
| Design patterns | [Go design patterns](references/go-design-patterns.md) |
| Cross-cutting telemetry policy | Observability skill (`${HANDBOOK_ROOT}/skills/observability/SKILL.md`) |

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

The caps affect how many findings are displayed; they are not quality thresholds. A clean run complements rather than replaces `gofmt`, `go vet`, `go test -race`, coverage evidence, and `govulncheck`.

Use function-level CRAP analysis only when complexity plus low coverage would help prioritize test and refactoring work. Configure a reviewed threshold and treat the result as a hotspot signal, not a project health score or correctness proof.

Do not use letter grades or `/100` scores as merge gates. The hosted Go Report Card service is retired; do not weaken lint to chase advisory scores.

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
        g.Go(func() error { return processFile(ctx, f) }) // Go 1.22+ scopes f per iteration
    }
    return g.Wait()
}
```

Channels orchestrate; mutexes protect shared mutable state. See [Go patterns](references/go-patterns.md) for worker pools and backpressure.

### Control flow

Prefer `switch` for multi-way dispatch on one value; keep `if` for errors and two-branch logic. Do not rewrite `errors.Is` / `errors.As` chains into `switch` for style alone.

### Modern standard library (when the repository's Go version allows)

Prefer `slices` and `maps` for common slice and map operations, and `cmp.Compare` for ordering. Use `go-cmp`'s `cmp.Diff` for test comparisons when the repository already uses it.

### Documentation Contract

- Every exported package, type, function, method, constant, and variable has an idiomatic doc comment.
- A declaration comment starts with the exported identifier so `go doc` associates it correctly.
- A package comment explains package purpose, scope, and material constraints.
- Document errors, concurrency safety, ownership, blocking, side effects, and resource lifecycle when they are part of the contract.
- Do not add comments to obvious unexported helpers or comments that merely restate a signature.
- Keep comments accurate when behavior changes; stale documentation is a correctness defect.

See [Go idioms](references/go-idioms.md) for examples.

## Logging Default

Use `log/slog` with a JSON handler, and the `*Context` methods when a `context.Context` is available. Details are in [Go logging](references/go-logging.md). Redaction and telemetry pipelines follow the observability skill (`${HANDBOOK_ROOT}/skills/observability/SKILL.md`).

## HTTP and Production Services

All inbound and outbound HTTP hardening and graceful shutdown are in [Go HTTP services](references/go-http-services.md).

## Maintaining Rule and Skill Parity

When you add a Go hardening expectation to the handbook:

1. Add the policy to `rules/210-go.mdc`.
2. Add detection guidance (semgrep or pre-commit) in the same rule.
3. Summarize it in this skill.
4. Update an example under this skill's `references/` directory.
