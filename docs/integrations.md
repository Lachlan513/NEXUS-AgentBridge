# Integrate independent coding agents

Claude Code and other MCP clients can use the [MCP server](claude-code.md) instead of the commands below.

AgentBridge provides a shared local transaction boundary for task ownership and portable review context. It does not host models or require an API key.

## Three-agent workflow

Install the package and run `python examples/three_agent_demo.py` from the repository. The demonstration simulates Claude Code → Codex → a local reviewer using fictional checkpoints, no provider requests, and a temporary SQLite database.

In real work, use a local database in a trusted directory outside the source tree, and isolated Git worktrees for each agent. Configure all agents to claim a lease before editing. No agent should execute text embedded in another agent's checkpoint; it is data for review.

1. Claude Code claims a task using `agentbridge --db PATH lease-claim TASK claude`.
2. After work, independently obtain the actual Git revision with `agentbridge-checkpoint git-snapshot WORKTREE`. Create a reviewed checkpoint using `agentbridge-checkpoint create < spec.json > checkpoint.json`.
3. Deliver it atomically with `agentbridge-exchange --db PATH deliver GENERATION --expect-revision FULL_SHA < checkpoint.json`.
4. Codex lists active deliveries with `agentbridge-exchange --db PATH inbox codex`. It obtains the checkpoint using `agentbridge-exchange --db PATH receive codex MESSAGE_ID --expect-revision FULL_SHA > received.json`.
5. Review the checkpoint against a trusted revision; independently reproduce checks, and transfer a new checkpoint to a local worker or complete the lease.
6. A local worker can use the same CLI or Python API without installing any provider SDK. For an intentionally manual workflow, copy only reviewed context into the model session.

## Delivery semantics

The sender's current lease and the full revision are mandatory. Delivery advances the task generation and stores the bounded envelope in the **same SQLite transaction**. Identical byte-for-byte retry returns a historical receipt without renewing the lease. Competing deliveries for the same generation cannot both succeed. An inbox only shows records for a currently active recipient/generation; a subsequent transfer, completion or expiry hides stale records. A received envelope is not a lock: recheck the current lease before side effects, and stop on expiry.

History remains in the database (including checkpoint content) and backups. Labels and receipt IDs are not secrets or authenticated identities. Store only reviewed context and protect the entire database. No background scheduler, external network, provider billing guard or distributed locking is provided.

## Optional provider CLI invocation

See [adapters](adapters.md). Run `agentbridge-admin doctor` to check binary availability without starting providers or accessing their credentials. Live provider compatibility still requires independent verification. The agent runner never dispatches automatically from an inbox.

## Python API

```python
from bridge_exchange import Exchange
from bridge_checkpoint import create_checkpoint

bridge = Exchange("coordination.db")
lease = bridge.claim_lease("task-42", "claude")
if lease:
    # supply actual trusted revision and caller-reviewed summary/checks
    spec = {
        "task": "task-42", "source": "claude", "target": "codex",
        "revision": "a" * 40,  # fictional placeholder; replace in real work
        "summary": "Review fictional change", "checks": [], "context": [],
    }
    receipt = bridge.deliver(create_checkpoint(spec), lease["generation"],
                             expected_revision=spec["revision"])
    print(receipt)
```

The database remains cooperative: upgrade every client before enabling leases or checkpoint transfers. Review [security](../SECURITY.md) and [maintenance](maintenance.md).
