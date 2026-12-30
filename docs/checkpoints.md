# Revision-bound checkpoints

The checkpoint tool packages a compact human-reviewable handoff tied to a Git commit, with structured check reports and a deterministic integrity digest. It does not invoke an AI, contact GitHub, or run checks on the caller's behalf.

## CLI

```sh
agentbridge-checkpoint git-snapshot .
agentbridge-checkpoint create --budget 4096 < examples/checkpoint.json > checkpoint.json
agentbridge-checkpoint verify --budget 4096 < checkpoint.json
```

Use the exact 40- or 64-character Git commit from the local snapshot in the input. Replace all fictional example values with reviewed, non-sensitive information. Pass `--expect-revision <actual-commit>` to verification when the receiving agent knows the expected revision. Exit 1 indicates an invalid envelope; a valid digest does not imply that any reported check actually passed.

The snapshot reads HEAD and Git's porcelain status from an explicitly supplied trusted repository; it detects HEAD changing during the inspection. Worktree changes can still occur after inspection. Ignored files are not included in the status.

## Protocol version 1

Input JSON must have exactly these keys:

- task, source, target: nonempty text identifiers (source and target differ).
- revision: full lowercase hexadecimal commit identifier (SHA-1 or SHA-256).
- summary: short nonempty description.
- checks: array of unique named entries, each with name, result (pass/fail/skip/unknown) and an evidence description. These are **caller-reported** results, not independent CI attestations.
- context: ordered array of strings.

Output has schema (integer 1), payload (the validated fields), and sha256 (lowercase digest). The digest is SHA-256 of the UTF-8 compact JSON serialization of the object containing only schema and payload, with sorted keys, no ASCII escaping, and separators comma and colon. This specifies the Python serializer used here; cross-language compatibility has not been validated.

Duplicate context strings are removed; remaining chunks are selected in input order if they fit. Metadata remains mandatory. The complete serialized envelope is subject to a byte limit including JSON escaping and digest. Defaults to 16 KiB with a 1 MiB hard maximum. It does not estimate model tokens. The verifier rejects duplicate JSON keys and unexpected fields.

## Trust

The digest is unkeyed and can be recomputed by anyone who changes the payload. It cannot establish author identity, prevent malicious alteration, prove CI results, or replace permission checks. Use trusted channels and independently inspect real revision and test evidence. Never upload private context inadvertently; generated checkpoint files are local by default.

## Review readiness policy

```sh
agentbridge-checkpoint evaluate --expect-revision ACTUAL_FULL_SHA \
  --require-check unit --require-check security < checkpoint.json
```

Alternatively pass `--workdir /path/to/trusted/repo` to read the local revision and reject a dirty worktree. The evaluator requires a trusted expected revision or explicit repository, and at least one required check. Missing, skipped, failed or unknown required checks block readiness. A failure reported for a non-required check also blocks readiness. Exit code 0 means the supplied information is ready for human review, 3 means a valid checkpoint did not satisfy policy, and 1 means malformed input or operational error.

The result always sets `authorized_to_deploy` to false and labels evidence as caller-reported. Independently verify actual test runs and approval status. A matching SHA-256 digest is not proof of the sender's identity or the truth of the contents.
