# Benchmarks

Both benchmarks run offline in seconds, use synthetic work and make no model calls. They do not measure token savings, development speed or quality.

## Coordination

```sh
python benchmark_coordination.py
```

It times 300 claim-and-finish cycles, starts 8 processes that race to claim the same 50 tasks (400 attempts), and times 300 `claim_task` calls to a real MCP server process.

Results from 30 December 2026, version 0.4.0a1, Python 3.12:

| Machine | Claim and finish, median / p95 | MCP claim, median / p95 | MCP start | Tasks claimed exactly once | Duplicate claims |
| --- | --- | --- | --- | --- | --- |
| [GitHub Ubuntu 26.04, 4 CPUs](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468) | 1.0 / 1.2 ms | 0.6 / 0.8 ms | 30 ms | 50 of 50 | 0 |
| [GitHub macOS 26 arm64, 3 CPUs](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679765177) | 1.8 / 4.0 ms | 1.4 / 2.8 ms | 80 ms | 50 of 50 | 0 |
| [GitHub Windows Server 2025, 4 CPUs](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468) | 53.9 / 81.7 ms | 27.6 / 41.3 ms | 212 ms | 50 of 50 | 0 |
| Maintainer's Linux server, 32 CPUs | 0.9 / 0.9 ms | 0.5 / 0.6 ms | 23 ms | 50 of 50 | 0 |

- Each row is a single run. Shared CI machines vary, so compare orders of magnitude, not decimals. The other Python versions on Ubuntu had medians up to 2.0 ms for claim and finish.
- Windows was roughly 50 times slower than Ubuntu here. The cause has not been investigated.
- Zero duplicates in a race is evidence, not proof. The guarantee comes from claiming inside one SQLite transaction.
- The MCP tool definitions are 4,799 bytes of JSON. A client may add them to the model's context, so the integration has a cost as well as a benefit.

## Context deduplication

Run `python benchmark_context.py`. The script generates 10,000 strings containing exactly 100 unique values, then selects unique chunks under a byte budget. The totals are 199,000 input bytes and 1,990 output bytes (99% smaller **in this deliberately repetitive synthetic workload**).

This is exact duplicate removal, not semantic compression. Unique inputs may see no reduction. The reported size excludes JSON overhead, model instructions and other prompt components.

## Still to measure

Realistic public workloads, provider token counts, task quality, and results reproduced by someone other than the maintainer.
