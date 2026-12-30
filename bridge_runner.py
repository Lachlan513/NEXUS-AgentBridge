"""Opt-in agent CLI execution. Dry-run by default; no shell invocation."""
import math
import shutil
import subprocess
from pathlib import Path


def run_agent(target, prompt, *, execute=False, timeout=120, workdir=None):
    commands = {"claude": ["claude", "-p"], "codex": ["codex", "exec", "-"]}
    if target not in commands:
        raise ValueError("Unsupported agent")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt required")
    if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Timeout must be finite and positive")
    command = commands[target]
    if not execute:
        return {"command": command, "executed": False}
    executable = shutil.which(command[0])
    if not executable:
        raise FileNotFoundError(command[0])
    if workdir is None:
        raise ValueError("Explicit working directory required for execution")
    path = Path(workdir).resolve(strict=True)
    if not path.is_dir():
        raise ValueError("Working directory must be a directory")
    # Provider settings govern tool access. This wrapper is NOT a sandbox.
    result = subprocess.run([executable, *command[1:]], input=prompt,
                            text=True, capture_output=True, cwd=path,
                            timeout=timeout, check=False)
    return {"executed": True, "returncode": result.returncode,
            "stdout": result.stdout, "stderr": result.stderr}
