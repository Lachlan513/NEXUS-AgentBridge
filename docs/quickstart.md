# Quickstart

Requires Python 3.10 or later. Clone this repository and run from its root:

```sh
python -m bridge_cli --db demo.db claim issue-1 claude
python -m bridge_cli --db demo.db claim issue-1 codex
python -m bridge_cli --db demo.db finish issue-1 claude --note tested
python -m bridge_cli --db demo.db list
python -m unittest discover -v
```

The second claim returns exit code 1 because the task is already owned. Agent names are labels, not authenticated identities. No model is invoked by these commands. Use a trusted local database, never store secrets in task notes, and do not commit database files.
