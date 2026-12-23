# ADR 0021: Metric snapshot extrema and trace exemplars

- **Status:** Superseded by [ADR 0022](0022-registry-captured-metric-exemplars.md)
- **Date:** 2026-12-23

## Context

Core `MetricSnapshot` is the provider-neutral contract consumed by metric exporters. The contract
carries histogram buckets and totals but cannot represent histogram extrema or trace-linked metric
observations. An adapter cannot add those values without defining a competing snapshot type or
coupling Core to an exporter SDK.

## Decision

Add optional `min`, `max`, and bounded `exemplars` fields to `MetricSnapshot`. Define a frozen
`MetricExemplar` with a finite observation value, nonnegative Unix nanosecond timestamp, and
nonzero lowercase hexadecimal W3C trace and span IDs. Core validates extrema only on histograms,
keeps exemplars bounded, and does not infer exemplars from request spans or retain them in the
in-process `MetricsRegistry`.

Exporter packages may translate these provider-neutral values into their own protocols. Trace IDs
must not be copied into metric labels because that would create high-cardinality dimensions.

## Alternatives considered

- **Define a separate exporter snapshot in each adapter:** rejected because each adapter would
  duplicate the same observation and trace identity contract.
- **Add OpenTelemetry SDK objects to Core:** rejected because Core owns backend-neutral contracts
  and must not depend on an exporter implementation.
- **Infer metric exemplars from the current request span:** rejected because aggregation and
  observation sampling policy belong to the instrumenting application or adapter, and inference
  would retain sensitive context implicitly.

## Compatibility and migration

The fields are optional and appended after the existing constructor fields, so existing positional
and keyword construction remains valid. Callers that provide extrema or exemplars receive strict
validation. No provider SDK or new runtime dependency is added.

## Evidence

- `tests/unit/test_metrics.py`
- `docs/observability/README.md`
