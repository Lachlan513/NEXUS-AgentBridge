# Security policy

Report vulnerabilities privately via GitHub private vulnerability reporting if available; otherwise open an issue with no exploit, secrets or private information and request a secure reporting route.

AgentBridge is an early prototype for trusted local collaborators. The SQLite database is not encrypted, and its events are not tamper-proof. Agent labels are not authenticated identities. Do not expose the database to other users or commit it, and do not store secrets in notes, memory, handoffs or usage records. Do not share the database over an unreliable network filesystem.

The MCP server listens only on standard input and output. It fixes the worker name at startup, runs only `git rev-parse` and `git status`, and never executes handoff text. A handoff can still influence the model that reads it, so keep the client's permission prompts on. Its default database is `~/.agentbridge/ledger.db`; the directory is created with owner-only access.

CLI adapters default to dry-run. Live usage may transmit data and spend provider allowance. The wrapper does not isolate an agent, restrict its permissions or guarantee that all descendants stop at timeout. Use a disposable workspace and the provider's appropriate permission controls. No private code or data is automatically collected.

Checkpoint digests are unkeyed integrity checks, not signatures, identity or authorization. Check results are caller-reported. Checkpoints may contain sensitive material; review before sending or committing, and use trusted channels. Git snapshots are informational, not proof of a build or test result.

Task leases fence cooperative ledger mutations, not process execution, file changes, authentication or external side effects. All clients of a leased database must support the lease schema; older versions can bypass lease fencing. Back up databases before upgrade and use trusted local clocks and storage. The review readiness policy is based on locally validated envelopes and reported results; it never confers deployment authorization.

The durable checkpoint inbox retains message bodies for recovery and history; a stale delivery receipt does not authorize work. The current generation must still be verified before side effects. Usage imports accept caller-supplied records only. Backup snapshots retain all sensitive contents, including historical messages; do not commit or share them and use trusted directories.
