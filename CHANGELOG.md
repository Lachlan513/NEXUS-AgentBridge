# Changelog

## 0.4.0a1 (experimental)

- Added `agentbridge-mcp`, a dependency-free MCP server with ten tools and a worker name fixed at startup.
- Added a Claude Code plugin and marketplace file.
- Handoffs made through MCP read the commit from Git and refuse uncommitted changes.
- Exchange inbox entries now include the checkpoint's `revision`. This is an additional field; existing fields and the database format are unchanged.
- Added a two-process Git example, a coordination benchmark, and checks that use the official MCP SDK and the real Claude Code CLI.
- Added Python 3.11 and 3.13 to CI, and a workflow that verifies the package published on PyPI.
- Documented compatibility, benchmark results and measured adoption. Rewrote the README with links that also work on PyPI.

## 0.3.0a1 (experimental)

- Added transactional checkpoint exchange and active-generation inbox, with safe replay handling.
- Added verified local SQLite backup, transactional idempotent usage import and offline doctor command.
- Added three-agent offline integration example and recovery/atomicity regression tests.
- Expanded CI to Windows and macOS; explicitly close SQLite connections in migration test fixtures.
- Added package artifacts, checksum workflow and explicitly opted-in Trusted Publisher publishing path.
- Expanded integration, maintenance and release documentation.

No live provider calls or external adoption are claimed.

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
