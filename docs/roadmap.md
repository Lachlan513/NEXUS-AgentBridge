# Roadmap

Implemented in the early MVP: local SQLite coordination, explicit handoff/recovery, persistent memory, context chunk deduplication, caller-supplied token accounting, dry-run CLI adapters, offline demonstration and regression tests.

Next steps:
- Validate live Claude Code and Codex against current supported CLIs.
- Add lease/fencing semantics for unattended recovery and stable worker identities.
- Design safer isolated execution, including permission and budget controls.
- Validate and document portable handoff schema and full prompt budgets.
- Add provider telemetry parsers and realistic public benchmark workloads.
- Test platform compatibility and solicit independent user feedback.
- Publish a versioned package once release checks and installation are verified.

No adoption, provider endorsement or approval is claimed.
