# Recoverable task ownership

AgentBridge supports two cooperative ownership modes in a single local SQLite ledger. Manual tasks use owner labels. Leased tasks additionally carry a monotonically increasing generation, which must be included in subsequent lease mutations.

## CLI workflow

Commands return JSON for leased operations. Generation 1 and 2 below assume a fresh task; always use the generation actually returned.

```sh
agentbridge --db demo.db lease-claim issue-42 claude --ttl 300
agentbridge --db demo.db lease-renew issue-42 claude 1 --ttl 300
agentbridge --db demo.db lease-transfer issue-42 claude 1 codex --note "Review tests"
agentbridge --db demo.db lease-finish issue-42 codex 2 --note "Review complete"
agentbridge --db demo.db status
```

A competing claim returns JSON null and exit code 1. An expired lease can be reclaimed by any cooperating worker; the old generation can no longer renew, finish, release or transfer that leased task. A release returns a task to queued state, retains the supplied note, and lets a subsequent claim allocate a new generation. Completed tasks cannot be reclaimed.

Use `leases` to list outstanding leases (including expired ones), `events TASK` for the task history and `status` for aggregate counts. `active` includes expired leases until explicitly reclaimed; `expired_leases` is a subset. The CLI exits 0 for success, 1 for rejected ownership operations, and 2 for invalid input or operational errors.

## Safety and migration

- The database is intended for trusted local collaborators, not untrusted network tenants.
- A generation fences only ledger operations through this version of AgentBridge. It is not a secret, an authentication token, or a mechanism to stop an expired process from editing files or taking other actions. Workers must cooperate, check results and use isolated workspaces; no unmanaged process should resume work merely because the lease expired.
- Manual active tasks are not automatically reclaimed. Manual methods refuse to mutate an active leased task, even if expired.
- Upgrade **all** readers and writers to this version before using leases. Older clients do not understand the lease table and can bypass its protections. Back up existing databases before upgrade. No existing task columns are removed or replaced.
- TTL is 1–86,400 seconds, measured using the SQLite host wall clock in whole seconds. A clock adjustment can affect expiry; use a reliable local clock. Renewals reset expiry to the current time plus the requested TTL.
- Use a trusted local filesystem; avoid unreliable network filesystems. Task notes and event history are plaintext, not tamper-proof. Never store secrets.

## Python API

```python
from agentbridge import Ledger

ledger = Ledger("demo.db")
lease = ledger.claim_lease("review", "worker-a", ttl=60)
if lease:
    generation = lease["generation"]
    moved = ledger.transfer_lease("review", "worker-a", generation, "worker-b")
    if moved:
        ledger.finish_lease("review", "worker-b", moved["generation"], "Reviewed")
```
