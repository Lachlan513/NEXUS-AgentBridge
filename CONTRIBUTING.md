# Contributing

AgentBridge is a small, local-first coordination project. Bug fixes, tests, documentation, supported CLI adapter improvements and independently reproducible examples are welcome.

## Reproduce locally

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m unittest discover -v
python demo_workflow.py
python examples/recovery_demo.py
python examples/three_agent_demo.py
agentbridge-admin doctor
```

Use Python 3.10 or newer. On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Git snapshot tests require a recent Git version with SHA-256 object-format support.

Before proposing a change:

1. Open a focused issue for substantial behavior changes.
2. Include a reproduction or test, and state what you actually ran.
3. Keep examples fictional or public. Never commit secrets, private context, databases or provider credentials.
4. Preserve backward compatibility or document the migration; keep runtime dependencies optional.
5. Clearly distinguish simulated, caller-reported and independently verified results.

Substantive, respectful contributions are welcome. Do not manufacture activity, engagement or test claims. For security-sensitive issues, follow [SECURITY.md](SECURITY.md).
