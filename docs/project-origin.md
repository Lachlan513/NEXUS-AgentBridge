# Project origin and scope

AgentBridge is a standalone public companion to the larger, private NEXUS project. Private collaboration records from December 2026 predate the creation of this public repository and describe practical needs for coordinating AI coding sessions: scoped task ownership, shared handoff records, exact source revisions, regression evidence, explicit approval boundaries and recovery after interrupted sessions.

On 30 December 2026, the public AgentBridge repository was established to implement generally useful versions of these patterns as a small Apache-2.0 Python tool. It is a new public implementation, not a public mirror or a release of the larger private codebase. Private source, records, commit history, infrastructure and secrets remain private.

The goal is an independent tool that other maintainers can install, inspect, test and extend. The public repository's own commits, test runs and sample workloads constitute its reproducible evidence. Private project development is context for the design; it does not imply established public adoption, downstream dependencies, prior package distribution, or independent provider endorsement.

## Design mapping

| Development problem | Standalone implementation |
| --- | --- |
| Conflicting agent work | Atomic task ledger |
| Lost session decisions | Namespaced local memory |
| Interrupted work | Explicit release and transfer |
| Stale handoff | Exact Git revision checks |
| Unsupported acceptance claim | Structured, explicitly caller-reported check results |
| Repeated context | Deduplication and bounded checkpoint envelopes |
| Unintended external action | Dry-run by default and explicit execution |

See the README for current capabilities, limitations and reproduction commands.
