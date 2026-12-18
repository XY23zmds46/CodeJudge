"""Summarize only stored decisions; never run generated code."""
import argparse
import json
from collections import defaultdict
from pathlib import Path


def summarize(events):
    groups = defaultdict(list)
    for row in events:
        model = row["trace"][0]["model"].split("Coder-")[-1].split("-")[0]
        label = "controls" if row["index"] is None else row["mode"]
        groups[(model, label)].append(row)
    lines = ["# Qwen local inference", "",
             "Exact = reference text restored, or a clean control accepted. "
             "Invalid includes malformed output and edits without a unique anchor. "
             "No generated C++ is executed. These are not functional pass rates.", "",
             "|Model|Condition|N|Exact|Invalid|Accepted|Truncated turns|Turns|Input tokens|Output tokens|",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for (model, label), rows in sorted(groups.items(), key=lambda kv: (
            float(kv[0][0].removesuffix('B')), kv[0][1])):
        trace = [t for r in rows for t in r['trace']]
        exact = sum(bool(r['exact']) for r in rows)
        invalid = sum(r['action'] == 'invalid' for r in rows)
        accepts = sum(r['action'] == 'accept' for r in rows)
        truncated = sum(t['finish'] == 'length' for t in trace)
        inp, out = [sum(t['usage'][k] for t in trace)
                    for k in ('prompt_tokens', 'completion_tokens')]
        lines.append(f'|{model}|{label}|{len(rows)}|{exact}|{invalid}|{accepts}|'
                     f'{truncated}|{len(trace)}|{inp}|{out}|')
    return '\n'.join(lines)+'\n'


def snapshot(folder):
    events = []
    for path in sorted(folder.glob("*/*.json")):
        events.append(json.loads(path.read_text(encoding="utf-8")))
    return events


def audited(events):
    from audit import grade
    from cases import load
    from collections import Counter

    config = load()[0]
    groups = defaultdict(Counter)
    for event in events:
        model = event["trace"][0]["model"].split("Coder-")[-1].split("-")[0]
        group = "controls" if event["index"] is None else event["mode"]
        groups[(model, group)][grade(event, config["seed"], config["count"])] += 1
    lines = ["## Allowlisted test replay", "",
             "Unreviewed patches are not executed. Only exact matches to trusted local code can pass.",
             "", "|Model|Condition|Passed|Failed|Invalid|Unreviewed|", "|---|---|---:|---:|---:|---:|"]
    for (model, group), stats in sorted(groups.items()):
        counts = [str(stats[k]) for k in ("pass", "fail", "invalid", "unreviewed")]
        lines.append("|" + "|".join([model, group, *counts]) + "|")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path, nargs="?", default=Path("build/local"))
    p.add_argument("--audit", action="store_true")
    args = p.parse_args()
    data = snapshot(args.folder)
    print(summarize(data))
    if args.audit:
        print(audited(data))
