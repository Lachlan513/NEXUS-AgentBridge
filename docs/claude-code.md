# Claude Code integration

`agentbridge-mcp` is a local [Model Context Protocol](https://modelcontextprotocol.io) server that speaks JSON-RPC over standard input and output. The plugin in `plugins/agentbridge` registers it and adds a short skill describing the workflow. Installation is in the [README](../README.md).

## Settings

| Option | Environment variable | Default |
| --- | --- | --- |
| `--db` | `AGENTBRIDGE_DB` | `~/.agentbridge/ledger.db` |
| `--agent` | `AGENTBRIDGE_AGENT` | `claude` |
| `--repo` | none | current directory (the plugin passes the project directory) |

Every session that should coordinate must use the same database. The default is shared by all your projects, so use task names that include the project, or set `AGENTBRIDGE_DB` per project. Two sessions with the same worker name are treated as one worker, although a task already claimed is still refused to the second one.

## Two sessions on one repository

```sh
git worktree add ../project-review --detach
AGENTBRIDGE_AGENT=writer claude                             # terminal 1
cd ../project-review && AGENTBRIDGE_AGENT=reviewer claude   # terminal 2
```

1. Ask the writer to claim a task, make the change, commit it and hand it to `reviewer`.
2. Ask the reviewer to check its inbox. It must check out the listed commit before the handoff can be read.
3. The reviewer reruns the checks, then finishes the task, releases it or hands it back.

## Tools

| Tool | Effect |
| --- | --- |
| `claim_task`, `renew_task` | Take or extend a lease (15 minutes unless `ttl` is given) |
| `finish_task`, `release_task` | Complete a task, or return it to the queue with a note |
| `hand_off_task` | Transfer a task with a checkpoint of the current commit |
| `list_inbox`, `receive_handoff` | Find and read handoffs, optionally applying the review gate |
| `bridge_status` | Task counts, outstanding leases and this session's worker name |
| `remember`, `recall` | Shared project notes |

Refusals come back as tool errors with a reason, so the model can act on them. The worker name is fixed at startup and no tool accepts another one.

## Trust

A handoff is text written by another agent. The server labels it as data, but a model can still be influenced by it, so keep Claude Code's normal permission prompts on. The server runs no commands from handoffs. It runs only `git rev-parse` and `git status` in the configured repository.

## Other MCP clients

Any client that can start a stdio server can use the same command, for example `agentbridge-mcp --agent codex --db PATH --repo WORKTREE`. The [compatibility page](compatibility.md) lists what has actually been tested.

## Troubleshooting

- **Failed to connect:** run `agentbridge-mcp --version` in the shell that starts Claude Code. If it is not found, the package is not on that PATH.
- **Not checked (folder not trusted):** `claude mcp list` tests servers only in folders you have opened and trusted in Claude Code.
- **Uncommitted changes:** untracked files count too. Commit or ignore them before handing off.
- **Task is unavailable:** `agentbridge --db ~/.agentbridge/ledger.db leases` shows who holds it and whether the lease expired.

## Repeat the checks

```sh
tools/check_claude_code.sh                                      # needs claude; no sign-in or model call
python -m pip install mcp && python tools/check_mcp_sdk.py      # official MCP SDK as the client
```
