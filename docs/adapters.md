# Local CLI adapters

The experimental Python adapter supports command previews for Claude Code and Codex. Calling run_agent with execute=True invokes an installed CLI and may consume the user's provider allowance. It is never enabled by default. Review prompts and run only in a trusted disposable working directory with appropriate provider permissions. The adapter does not enforce a sandbox or spending limit. Live provider compatibility is not yet verified.

```python
from bridge_runner import run_agent
print(run_agent("claude", "Review a sample function"))
```
