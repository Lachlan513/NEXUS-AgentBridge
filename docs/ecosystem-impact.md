# Ecosystem impact

This page records measured results only. Collected 30 December 2026, the day the repository became public.

**Summary: AgentBridge works on the platforms listed in the [compatibility page](compatibility.md). It has no known users, contributors or dependent projects outside its maintainer yet.**

## Independent adoption

| Measure | Value | Source |
| --- | --- | --- |
| GitHub stars, forks, watchers | 0, 0, 0 | GitHub API |
| Contributors other than the maintainer | 0 | GitHub API |
| Issues or pull requests from others | 0 | GitHub API |
| Dependent repositories and packages | 0 and 0 | [GitHub dependents page](https://github.com/Lachlan513/NEXUS-AgentBridge/network/dependents) |
| Public code mentioning `nexus-agentbridge` outside the maintainer's account | 0 results | GitHub code search |
| PyPI downloads | Not available yet | pypistats.org had no record of the package |

Repeat the GitHub and PyPI figures with `python tools/collect_adoption.py`. Download counts, once they exist, will include CI, mirrors and the maintainer, so they should not be read as users.

## Maintainer use

These are the maintainer's own activities, not adoption.

- **NEXUS and ARE** are private projects of the same maintainer. Both already coordinate several coding agents with their own in-house task claims, written handoffs and commit-specific test evidence. That experience led to AgentBridge's design. On 30 December 2026 a search of both projects found no use of the AgentBridge package, so neither is counted as a user. Because they are private, readers cannot verify this paragraph.
- **Live Claude Code trial.** On 30 December 2026 two separate Claude Code 2.1.358 sessions (Claude Haiku 5.5, Linux) used the MCP server on a small throwaway repository. The first claimed a task and handed off a commit, reporting its `unit` check as skipped. The second found the handoff, applied the review gate, and released the task because the required check had not passed. This was one scripted trial, not a study.

## What anyone can verify

| Claim | How to check |
| --- | --- |
| Claude Code connects to the server, directly and as a plugin | `tools/check_claude_code.sh`, also run in [CI](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml) |
| The protocol works with an independent implementation | `python tools/check_mcp_sdk.py`, using the official MCP SDK |
| Two agents can exchange real Git work safely | `python examples/mcp_two_agents.py` |
| Racing processes never both win a task | `python benchmark_coordination.py` |

## Not established

- Any benefit to development speed, quality or token use.
- Use by anyone other than the maintainer.
- Endorsement by Anthropic, OpenAI or any other organisation.

If you use AgentBridge, an [issue](https://github.com/Lachlan513/NEXUS-AgentBridge/issues) describing what worked or failed is the most useful evidence you can add. Please report only what you actually ran.
