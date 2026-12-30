# Roadmap

## Added in 0.4.0a1

- MCP server and Claude Code plugin, checked against the real Claude Code CLI on Linux and macOS.
- Two-process Git example, coordination benchmark, compatibility matrix and measured adoption page.

## Implemented in the 0.3.0a1 development version

- Local transactional coordination, explicit handoff, expiring leases and stale-generation rejection.
- Persistent namespaced memory and caller-supplied usage accounting.
- Revision-bound portable checkpoints, full-envelope byte budgets, digest verification and local review gates.
- Dry-run Claude Code/Codex adapter, offline demonstration and regression tests.

- Atomic checkpoint exchange, idempotent usage import, checked database backup and offline three-agent example.
- Wheel/sdist build workflow with opt-in registry publishing configuration.

## Next

- Validate Codex and other MCP clients against installed versions.
- Design safer isolated execution with explicit permission and budget controls.
- Validate normalized usage imports against documented provider export formats and real measured token counts.
- Add real public benchmark workloads, qualitative task outcomes and independent reproduction.
- Gather independent usage feedback through ordinary issues and substantive contributions.

The repository is early-stage. No provider endorsement, independent adoption or security certification is claimed.
