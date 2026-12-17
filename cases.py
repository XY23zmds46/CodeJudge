"""Load benchmark cases and check the source digest."""
import hashlib
import json

from benchmark import RESULTS, candidate


def load():
    rows = [json.loads(line) for line in (RESULTS / "cases.jsonl").read_text(
        encoding="utf-8").splitlines()]
    for r in rows:
        src = candidate(r["task"], r["index"])
        if hashlib.sha256(src.encode()).hexdigest() != r["sha256"]:
            raise ValueError("Source drift. Rebuild cases.jsonl.")
    return rows
