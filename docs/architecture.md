# Architecture

AgentBridge is a dependency-light local coordination tool, not an agent hosting service.

```mermaid
flowchart TD
    A[Claude Code session] --> S[MCP server, one per session]
    S --> C[AgentBridge CLI or Python API]
    B[Codex or other local worker] --> C
    C --> L[SQLite task and lease ledger]
    C --> M[Namespaced project memory]
    C --> U[Reported usage accounting]
    A --> P[Revision-bound checkpoint]
    P --> G[Local review gate]
    G --> B
    C -. optional explicit execution .-> R[Installed provider CLI]
```

| Component | Responsibility |
| --- | --- |
| agentbridge.py | Transactional task operations, leases, history, memory and accounting |
| bridge_cli.py | Local commands, JSON output and explicit execution entry point |
| bridge_context.py | Exact-string deduplication within a context byte budget |
| bridge_handoff.py | Simple portable JSON handoffs |
| bridge_checkpoint.py | Full-envelope budgets, revision checks, integrity and review policy |
| bridge_exchange.py | Atomic checkpoint delivery plus task lease transfer and active recipient inbox |
| bridge_admin.py | SQLite online backup, usage import and local executable checks |
| bridge_mcp.py | MCP stdio server with a fixed worker name and Git-observed revisions |
| bridge_runner.py | Opt-in CLI adapter with timeout, working directory and no shell invocation |

## Intended workflow

Each cooperating agent claims a task before editing. It renews its lease as needed and works in an isolated workspace. The agent builds a compact checkpoint containing the precise Git revision, summary, required context and reported check outcomes. The next agent verifies the checkpoint and compares the revision against a trusted local source, then reviews actual independent test evidence before proceeding. Transfer or release ownership explicitly; use the returned generation for all subsequent lease mutations.

The review gate rejects stale revisions and incomplete required checks. It is not a deployment approval, attestation, or verification of third-party CI. The execution adapter inherits provider permissions, and no distributed lock or multi-tenant access control is provided.
