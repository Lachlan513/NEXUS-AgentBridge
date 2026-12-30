# Packaging and releasing

Python 3.10+; no third-party runtime requirements. The public CI checks the source and installs a wheel into an environment outside the checkout.

Build a wheel locally:

```sh
python -m pip wheel --no-deps --wheel-dir dist .
python -m pip install --no-deps dist/nexus_agentbridge-*.whl
agentbridge-admin doctor
```

Use a clean virtual environment. The version in pyproject.toml is authoritative; `bridge_mcp.py` and the plugin manifest must match it, which the tests check. Do not overwrite registry versions; release prereleases as prereleases.

## After publishing

Run the **Verify published package** workflow with the exact version. It installs from PyPI on Linux, macOS and Windows, runs the MCP checks and, on Linux and macOS, connects the real Claude Code CLI.

## GitHub package build / PyPI

The **Package release** workflow can be run manually on the intended revision from Actions and creates downloadable wheel/sdist artifacts plus SHA-256 checksums. Publication is off by default. Only the main branch can request the optional PyPI step.

Before the actual registry upload, the package name must be available (or already owned by the maintainer). A maintainer must configure a PyPI account and [pending Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) (or an existing project's publisher) as follows:

- Owner: Lachlan513
- Repository: NEXUS-AgentBridge
- Workflow: package-release.yml
- Environment: pypi

Configure the GitHub `pypi` environment to restrict release access to trusted branches and require appropriate approval where supported. Do not add long-lived tokens to source. Review a passing package artifact build, then explicitly dispatch with the publication checkbox enabled. OIDC permissions exist only on the publication job; no pull request or ordinary push publishes anything. The first prerelease, 0.3.0a1, was published successfully via this workflow. The maintainer downloaded and installed it from PyPI in a clean macOS Python 3.14.3 virtual environment and ran the CLI help and doctor commands. See the [registry listing](https://pypi.org/project/nexus-agentbridge/0.3.0a1/) and [release workflow run](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/runs/52675518607). The workflow reports digital attestation generation and upload; inspect registry provenance before relying on it. These results establish distribution and a maintainer smoke test, not independent adoption or live provider compatibility.

The project remains experimental. Release notes should distinguish locally passing tests, hosted CI results and unverified real-model behavior.
