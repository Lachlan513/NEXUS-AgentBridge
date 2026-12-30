"""Deterministic context deduplication with an explicit byte budget."""
import hashlib

def select_context(chunks, max_bytes):
    if max_bytes < 0:
        raise ValueError("Budget must be nonnegative")
    seen = set()
    selected = []
    used = 0
    for chunk in chunks:
        raw = chunk.encode("utf-8")
        digest = hashlib.sha256(raw).digest()
        if digest in seen or used + len(raw) > max_bytes:
            continue
        seen.add(digest)
        selected.append(chunk)
        used += len(raw)
    return selected
