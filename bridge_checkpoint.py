"""Portable, revision-bound agent checkpoint envelopes (no network access)."""
import argparse
import hashlib
import hmac
import json
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_BUDGET = 16384
MAX_BYTES = 1048576
FIELDS = {"task", "source", "target", "revision", "summary", "checks", "context"}


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _budget(value):
    if type(value) is not int or not 1 <= value <= MAX_BYTES:
        raise ValueError("Invalid byte budget")


def _label(value, limit=256):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("Invalid text field")


def _revision(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", value):
        raise ValueError("Expected full lowercase Git commit SHA")


def _validate(payload):
    if not isinstance(payload, dict) or set(payload) != FIELDS:
        raise ValueError("Unexpected checkpoint fields")
    for name in ("task", "source", "target"):
        _label(payload[name])
    if payload["source"] == payload["target"]:
        raise ValueError("Handoff target must differ")
    _revision(payload["revision"])
    _label(payload["summary"], 8192)
    if not isinstance(payload["context"], list) or not all(isinstance(c, str) for c in payload["context"]):
        raise ValueError("Context must be a list of strings")
    if not isinstance(payload["checks"], list) or len(payload["checks"]) > 100:
        raise ValueError("Invalid checks")
    seen = set()
    for check in payload["checks"]:
        if not isinstance(check, dict) or set(check) != {"name", "result", "evidence"}:
            raise ValueError("Invalid check")
        _label(check["name"])
        _label(check["evidence"], 2048)
        if check["name"] in seen or check["result"] not in ("pass", "fail", "skip", "unknown"):
            raise ValueError("Duplicate check or unknown result")
        seen.add(check["name"])


def _envelope(payload):
    body = {"schema": 1, "payload": payload}
    return _encode({**body, "sha256": hashlib.sha256(_encode(body)).hexdigest()})


def create_checkpoint(spec, max_bytes=DEFAULT_BUDGET):
    """Deduplicate context and keep the ENTIRE serialized envelope within budget."""
    _budget(max_bytes)
    _validate(spec)
    payload = {**spec, "context": []}
    used = len(_envelope(payload))
    if used > max_bytes:
        raise ValueError("Required metadata exceeds byte budget")
    seen = set()
    for chunk in spec["context"]:
        if chunk in seen:
            continue
        seen.add(chunk)
        extra = len(_encode(chunk)) + int(bool(payload["context"]))
        if used + extra <= max_bytes:
            payload["context"].append(chunk)
            used += extra
    return _envelope(payload)


def _unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key")
        obj[key] = value
    return obj


def verify_checkpoint(raw, max_bytes=DEFAULT_BUDGET, expected_revision=None):
    """Validate structure, digest, byte budget and optional exact revision.

    The unkeyed digest detects corruption, not malicious forgery. Check results
    are supplied by the creator, never evidence of independently verified CI.
    """
    _budget(max_bytes)
    if not isinstance(raw, bytes) or len(raw) > max_bytes:
        raise ValueError("Checkpoint exceeds byte budget")
    try:
        envelope = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
        if not isinstance(envelope, dict) or set(envelope) != {"schema", "payload", "sha256"}:
            raise ValueError("Unexpected envelope fields")
        if type(envelope["schema"]) is not int or envelope["schema"] != 1:
            raise ValueError("Unknown schema")
        payload = envelope["payload"]
        _validate(payload)
        canonical = json.loads(_envelope(payload))
        if not isinstance(envelope["sha256"], str) or not hmac.compare_digest(
                canonical["sha256"], envelope["sha256"]):
            raise ValueError("Digest mismatch")
        if expected_revision is not None:
            _revision(expected_revision)
            if payload["revision"] != expected_revision:
                raise ValueError("Revision mismatch")
        return payload
    except (UnicodeError, TypeError, RecursionError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid checkpoint") from exc


def git_snapshot(workdir):
    """Read exact commit and dirty-worktree indicator from an explicit local repo."""
    root = Path(workdir).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected repository directory")

    def git(*args):
        return subprocess.run(["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(root), *args],
                              text=True, capture_output=True, timeout=15, check=True).stdout

    revision = git("rev-parse", "--verify", "HEAD^{commit}").strip()
    _revision(revision)
    dirty = bool(git("status", "--porcelain=v1", "--untracked-files=normal"))
    if git("rev-parse", "--verify", "HEAD^{commit}").strip() != revision:
        raise ValueError("HEAD changed during snapshot")
    return {"revision": revision, "dirty": dirty}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
        if name == "verify":
            p.add_argument("--expect-revision")
    p = sub.add_parser("git-snapshot")
    p.add_argument("workdir")
    args = parser.parse_args(argv)
    try:
        if args.command == "git-snapshot":
            print(json.dumps(git_snapshot(args.workdir), sort_keys=True))
        else:
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("Input too large")
            if args.command == "create":
                spec = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
                sys.stdout.buffer.write(create_checkpoint(spec, args.budget))
            else:
                result = verify_checkpoint(raw, args.budget, args.expect_revision)
                print(json.dumps({"valid": True, "revision": result["revision"],
                                  "check_count": len(result["checks"]),
                                  "context_count": len(result["context"])}))
    except (ValueError, TypeError, RecursionError, OSError, subprocess.SubprocessError) as exc:
        print(f"Checkpoint failed: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
