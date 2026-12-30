"""Opt-in local CLI execution. No shell, no automatic execution."""
import shutil
import subprocess

def run_agent(target, prompt, *, execute=False, timeout=120):
    commands = {"claude": ["claude", "-p"], "codex": ["codex", "exec"]}
    if target not in commands:
        raise ValueError("Unsupported agent")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt required")
    command = commands[target]
    if not execute:
        return {"command": command, "executed": False}
    executable = shutil.which(command[0])
    if not executable:
        raise FileNotFoundError(command[0])
    # Use stdin so prompt content cannot become CLI options.
    args = [executable, *command[1:]]
    if target == "codex":
        args.append("-")
    result = subprocess.run(args, input=prompt, text=True, capture_output=True,
                            timeout=timeout, check=False)
    return {"executed": True, "returncode": result.returncode,
            "stdout": result.stdout, "stderr": result.stderr}
