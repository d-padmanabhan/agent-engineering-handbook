# Go logging

**Default for new code:** `log/slog` with JSON handler. Use structured logging; backends can change without rewriting call sites.

```go
opts := &slog.HandlerOptions{AddSource: true, Level: slog.LevelInfo}
logger := slog.New(slog.NewJSONHandler(os.Stderr, opts))
slog.SetDefault(logger)
```

`slog.NewJSONHandler` emits one JSON object per line (NDJSON-friendly for containers). When telemetry uses OTLP or another native pipeline, follow the observability skill for transport; not every deployment requires NDJSON files.

## Calling conventions (prefer top)

```go
// Avoid: mixed key/value types without slog.Attr
slog.Info("request", "method", "GET", "status", 200)

// Preferred: context for trace correlation
slog.InfoContext(ctx, "request", slog.String("method", "GET"), slog.Int("status", 200))

// Safest hot paths: LogAttrs
logger.LogAttrs(ctx, slog.LevelInfo, "request", slog.String("method", "GET"))
```

## OpenTelemetry correlation

When the service runs on OpenTelemetry, use the `otelslog` bridge and **always** use `*Context` log methods so spans correlate:

```go
import "go.opentelemetry.io/contrib/bridges/otelslog"

logger := otelslog.NewLogger("svc", otelslog.WithLoggerProvider(provider))
slog.SetDefault(logger) // affects package-level slog calls; loggers created earlier keep their handler
logger.InfoContext(ctx, "processing", slog.String("order_id", id))
```

## Redaction

Implement `slog.LogValuer` on sensitive types so call sites cannot accidentally log secrets:

```go
type APIKey string
func (APIKey) LogValue() slog.Value { return slog.StringValue("REDACTED") }
```

`LogValue` runs only when the `APIKey` itself is a log attribute value. A struct that contains an `APIKey` field is serialized by `JSONHandler` with `encoding/json`, and `fmt` formatting prints the raw string, so both leak the secret. Implement `LogValuer` on the containing type, or log only non-secret fields, and never interpolate secrets into messages.

Centralize field redaction policy with the observability skill.

## When to change backend

| Need | Choice |
|------|--------|
| Default | `slog` + `JSONHandler` |
| OTel | `slog` + `otelslog` |
| Profiling shows logging hot | `phuslu/log` as slog backend (evaluate maintainer risk) |
| Maximum throughput, native API OK | `zerolog` native API (not as slog backend for hot paths) |
| Advanced cores / test observers | `zap` native |
| Human CLI output | `charmbracelet/log` as slog backend |
| Legacy logrus | Migrate new code to slog; do not start greenfield on logrus |

**Footguns:**

- `zerolog` as a slog backend can be much slower than native zerolog on `WithAttrs` heavy paths.
- `zerolog` chains need `.Msg()` / `.Send()` or entries are dropped and pooled events may leak.
- `zap.SugaredLogger` adds allocations from variadic boxing.
- `slog` has no built-in TRACE/FATAL; map levels explicitly if required.

## CI

```bash
go install go-simpler.org/sloglint/cmd/sloglint@v0.12.0  # pin; update deliberately
sloglint -no-mixed-args -static-msg ./...
```

Extended rationale and benchmarks: `210-go.mdc` §7 (Logging). Cross-language schemas and cardinality: observability skill.
