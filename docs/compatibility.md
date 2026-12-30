# Compatibility

Tested on 30 December 2026 with AgentBridge 0.4.0a1. "Pass" means the complete CI job succeeded: the 75 unit tests, package installation, command line, all offline examples, the benchmark and the MCP SDK check. Nothing is marked as passing because it is expected to work.

## Platforms

| System | Python | Result | MCP SDK used as the client | Claude Code 2.1.358 |
| --- | --- | --- | --- | --- |
| Ubuntu 26.04, x86-64 | 3.10 | [Pass](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468) | 1.30.0 | Not tested |
| Ubuntu 26.04, x86-64 | 3.11, 3.13, 3.14 | [Pass](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468) | 2.4.1 | Not tested |
| Ubuntu 26.04, x86-64 | 3.12 | [Pass](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468) | 2.4.1 | [Connects](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468) |
| macOS 26, arm64 | 3.12 | [Pass](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679765177) | 2.4.1 | [Connects](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468) |
| Windows Server 2025, x86-64 | 3.12 | [Pass](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52679831468), 1 POSIX-only test skipped | 2.4.1 | Not tested |

Both linked runs show an overall failure because GitHub had no macOS runner available for one job in each: the Claude Code job in the first and the test job in the second. Those jobs were cancelled before starting. The macOS suite result is from the first run, before a small fix to MCP error handling. Later results are on the [Tests workflow](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml).

"Connects" means Claude Code validated the plugin, installed it, started the server and completed the MCP handshake, both as a plugin and as a directly registered server. No model was involved.

## Clients

| Client | Status |
| --- | --- |
| Claude Code 2.1.358 with a live model | Worked in one trial on Linux ([details](ecosystem-impact.md#maintainer-use)). Not tested live on macOS or Windows. |
| Official MCP Python SDK 1.30.0 and 2.4.1 | Pass |
| Claude Code before 2.1.358 | Not tested. The one-line plugin install needs 2.1.275 or later. |
| Codex CLI | Not tested. The example gives a worker the name `codex`, but Codex itself does not run. |
| Other MCP clients | Not tested |

The server offers MCP protocol versions 2025-06-18, 2025-03-26 and 2024-11-05. The SDK checks negotiated 2025-06-18; the oldest version is covered only by a unit test and 2025-03-26 is untested.

## Not supported

- A database on a network drive.
- Clients older than 0.2.0 on a database that uses leases.
- Python built without SQLite.
