# Changelog

## 0.2.0 (development version)

- Added recoverable leases with expiring ownership, renewal and generation fencing.
- Added review readiness evaluation against an expected commit and required reported checks.
- Added aggregate status, CLI error handling, migration and architecture documentation.
- Expanded regression tests, multi-version CI and installed-wheel smoke tests.
- Added contributor issue and pull request templates.

Upgrade all ledger clients before using leases; older clients do not understand the lease table.

## 0.1.0 (development MVP)

- Added a local transactional task ledger with explicit handoff, release and recovery.
- Added event history, namespaced persistent memory and source-labelled usage accounting.
- Added bounded deduplicated JSON handoffs and CLI commands.
- Added dry-run Claude Code and Codex command adapters with explicit execution workspace.
- Added offline demonstration, synthetic benchmark, regression tests and documentation.

No tagged release or registry publication is implied by this changelog.

### Revision-bound checkpoint extension

- Added a versioned checkpoint envelope, full serialized UTF-8 budget and SHA-256 integrity digest.
- Added local Git snapshot inspection for SHA-1 and SHA-256 repositories and optional expected-revision verification.
- Added a public origin statement, checkpoint specification, example and independent tests.
