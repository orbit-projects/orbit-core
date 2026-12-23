# ADR 0022: Registry-captured metric exemplars

- **Status:** Accepted
- **Date:** 2026-12-23
- **Supersedes:** [ADR 0021](0021-metric-snapshot-exemplars.md)

## Context

ADR 0021 added provider-neutral exemplar fields to `MetricSnapshot` but left the Core registry
unable to populate them. Exporters consequently received only aggregate histograms, so an
application could not correlate an observed value with the active trace through the standard
registry and exporter path.

## Decision

When a histogram observation occurs while both a valid trace ID and span ID are bound in the
current runtime context, the registry retains that observed value with a Unix nanosecond timestamp
as a `MetricExemplar`. Keep only the most recent 32 exemplars per histogram series. Observations
outside a valid traced span continue to update aggregates without an exemplar. Counters and gauges
do not retain exemplars.

Core remains backend-neutral: the registry stores only bounded validated identifiers and numeric
observations. Exporters decide how to encode exemplars and must not turn trace IDs into metric
labels. Existing metric values, bucket totals, labels, and snapshot constructor compatibility do
not change.

## Alternatives considered

- **Infer exemplars from spans during snapshot export:** rejected because it would associate an
  aggregate with unrelated observations and retain trace context after the measured event.
- **Capture every observed sample:** rejected because series cardinality already has a separate
  bound and exemplar storage needs its own fixed cap.
- **Leave exemplar collection to providers:** rejected because providers cannot reliably access
  the Core request context at observation time and would need to redefine the shared metric API.

## Compatibility and migration

No new dependencies or public constructor parameters are introduced. Existing snapshots without
an active trace remain unchanged. Applications that observe histograms inside a traced span may
now expose up to 32 recent trace and span IDs per series through configured exporters; operators
should review their exporter access controls and retention policies accordingly.

## Evidence

- `tests/unit/test_metrics.py`
- `docs/observability/README.md`
- Orbit Observability's fake-provider correlated telemetry example
