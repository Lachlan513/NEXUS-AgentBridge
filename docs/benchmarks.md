# Context benchmark

Run `python benchmark_context.py` from the repository root. The script generates 10,000 strings containing exactly 100 unique values, then selects unique chunks under a byte budget. The deterministic payload totals are 199,000 input bytes and 1,990 output bytes (99% smaller **in this deliberately repetitive synthetic workload**).

This is exact duplicate removal, not semantic compression. Unique inputs may see no reduction. The reported size excludes JSON serialization overhead, model instructions and other prompt components. Duration is measured locally and varies by hardware. No model calls, token savings, user adoption or production performance are inferred.

Future work: compare realistic consented or public workloads, include full prompt sizes and provider token telemetry, report task quality and independent reproducibility.
