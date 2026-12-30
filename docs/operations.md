# Operations and reliability

## Signals to measure

- Event freshness: age of the latest received and processed event.
- Processing lag: queue depth and oldest queued event age.
- Correctness: duplicate rate, validation failures, and reconciliation mismatches.
- Availability: adapter connection health and downstream dependency health.
- Recovery: reconnect count, recovery duration, and unresolved gaps.
- Performance: throughput and p50/p95/p99 processing duration.

## Failure policy

- Validate before business processing.
- Quarantine permanent contract failures.
- Retry transient failures with a bounded retry budget.
- Keep queue capacity bounded and apply backpressure.
- Advance any external checkpoint only after durable processing.
- Do not claim exactly-once delivery from an at-least-once transport. Prefer idempotent effects.

## Production hardening checklist

- Replace local SQLite with a supported shared persistence layer.
- Use a durable broker for multi-process deployments.
- Add structured logs, metrics, traces, and alerting.
- Add authenticated health and readiness endpoints.
- Store secrets in a managed secret store.
- Define tenant isolation and data-retention policies.
- Test disconnect, duplicate, late, malformed, and replay scenarios.
- Benchmark with documented hardware, data shape, and test duration.
