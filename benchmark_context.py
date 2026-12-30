"""Reproducible synthetic context deduplication benchmark."""
import json
import time
from bridge_context import select_context

def main():
    chunks = [f"synthetic context {i % 100}" for i in range(10000)]
    before = sum(len(x.encode("utf-8")) for x in chunks)
    start = time.perf_counter()
    selected = select_context(chunks, before)
    elapsed = time.perf_counter() - start
    after = sum(len(x.encode("utf-8")) for x in selected)
    print(json.dumps({"input_bytes": before, "output_bytes": after, "elapsed_seconds": elapsed, "synthetic": True, "model_tokens_measured": False}))

if __name__ == "__main__":
    main()
