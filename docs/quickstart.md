# Quickstart

To use AgentBridge from Claude Code, follow the [README](../README.md) and the [Claude Code guide](claude-code.md). This page covers the command line.

```sh
python -m venv .venv
source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install nexus-agentbridge==0.4.0a1
agentbridge-admin doctor
```

From the installed package, choose a database in a trusted local directory and use distinct worker labels. The examples use fictional identifiers.

```sh
agentbridge --db demo.db claim issue-1 claude
agentbridge --db demo.db claim issue-1 codex
agentbridge --db demo.db remember example build-note "Run tests before completion"
agentbridge --db demo.db recall example build-note
agentbridge --db demo.db transfer issue-1 claude codex --note "Ready for review"
agentbridge --db demo.db release issue-1 codex --note "Interrupted, resume review"
agentbridge --db demo.db claim issue-1 reviewer
agentbridge --db demo.db finish issue-1 reviewer --note "Done"
agentbridge --db demo.db events issue-1
agentbridge --db demo.db list
```

The second claim exits with code 1. The original owner must stop working before transferring/releasing the task. Do not reuse worker labels for simultaneously active processes. Recovery is manual: a trusted collaborator can use the recorded owner label to release a task only after confirming the previous process stopped. It is not an authorization mechanism.

Use `agentbridge --help` for commands; `agentbridge transfer --help` for command-specific guidance.

From a source checkout, the offline demo (`python demo_workflow.py`) does not invoke a live model. No credentials are required. Keep the SQLite file private and out of Git. Never put private context or secrets in shell arguments or the ledger.
