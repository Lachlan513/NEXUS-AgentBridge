#!/usr/bin/env bash
# Install the plugin into a throwaway Claude Code profile and confirm that Claude Code
# connects to the server. Needs `claude` and `agentbridge-mcp` on PATH.
# No sign-in, model call or change to your own Claude Code configuration.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
export CLAUDE_CONFIG_DIR="$temp/config" AGENTBRIDGE_DB="$temp/ledger.db"
mkdir -p "$CLAUDE_CONFIG_DIR" "$temp/project"
claude --version
claude plugin validate "$root"
claude plugin validate "$root/plugins/agentbridge"
cd "$temp/project"

echo "== direct MCP registration"
claude mcp add --scope user agentbridge -- agentbridge-mcp
# Health checks run only in trusted folders. Trust this empty folder, in this profile only.
python3 - "$CLAUDE_CONFIG_DIR/.claude.json" "$(pwd -P)" <<'PY'
import json, sys
path, folder = sys.argv[1:]
with open(path, encoding="utf-8") as source:
    config = json.load(source)
config.setdefault("projects", {}).setdefault(folder, {})["hasTrustDialogAccepted"] = True
with open(path, "w", encoding="utf-8") as target:
    json.dump(config, target)
PY
claude mcp list | tee "$temp/direct.txt"
grep -E 'agentbridge.*Connected' "$temp/direct.txt" >/dev/null
# The server must have received AGENTBRIDGE_DB from the environment Claude Code runs in.
test -f "$AGENTBRIDGE_DB" && rm "$AGENTBRIDGE_DB"
claude mcp remove --scope user agentbridge

echo "== plugin installation"
claude plugin marketplace add "$root"
claude plugin install agentbridge@nexus-agentbridge
claude mcp list | tee "$temp/plugin.txt"
grep -E 'agentbridge.*Connected' "$temp/plugin.txt" >/dev/null
test -f "$AGENTBRIDGE_DB"
echo "Claude Code integration check passed"
