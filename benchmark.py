"""Run reviewed C++ mutations and collect reproducible differential evidence."""
import argparse
import hashlib
import json
import subprocess
from functools import lru_cache
from pathlib import Path

from corpus import MUTATIONS, generate, mutate, reduce_rows, render
from judge import ROOT, compile_cpp

RESULTS = ROOT / "results"
BUILD = ROOT / "build"


def candidate(task, index=None):
    source = (ROOT / "tasks" / task / "solution.cpp").read_text(encoding="utf-8")
    if index is not None:
        source = mutate(source, MUTATIONS[task][index])
    return source.split("#ifndef CODEJUDGE_STRESS")[0].rstrip()


def build(task, index=None):
    return compile_batch(task, candidate(task, index))


def compile_batch(task, trusted_source):
    call = ("solve_fenwick(in,out);" if task == "fenwick" else
            f"out<<solve_{task}(in);")
    code = trusted_source + """
#include <sstream>
int main()
{
    int count;
    std::cin>>count;
    for(int i=0;i<count;++i)
    {
        std::istream &in=std::cin;
        std::ostringstream out;
        CALL
        if(!in) return 2;
        std::cout<<out.str()<<"#\\n";
        std::string rest;
        std::getline(in,rest,'@');
    }
    return 0;
}
""".replace("CALL", call).replace("    ", "\t")
    folder = BUILD / "generated"
    folder.mkdir(parents=True, exist_ok=True)
    src = folder / (hashlib.sha256(code.encode()).hexdigest() + ".cpp")
    src.write_text(code, encoding="utf-8")
    return compile_cpp(src, BUILD / "cache")[0]


def execute(exe, inputs):
    # Delimit each test explicitly: some mutations consume fewer tokens.
    payload = str(len(inputs)) + "\n" + "@\n".join(inputs) + "@\n"
    proc = subprocess.run([exe], input=payload, capture_output=True, timeout=10,
                          text=True, check=True)
    values = proc.stdout.split("#\n")
    if len(values) != len(inputs)+1 or values[-1]:
        raise ValueError("Invalid framing")
    return [v.strip() for v in values[:-1]]


def split_pool(task, seed, count, forbidden):
    items = []
    while len(items) < count:
        arg, rows = generate(task, seed)
        text = render(task, arg, rows)
        if text not in forbidden:
            forbidden.add(text)
            items.append((seed, arg, rows, text))
        seed += 1
    return items


def benchmark(task, seed, count):
    ref = build(task)
    seen = set()
    feedback = split_pool(task, seed, count, seen)
    hidden = split_pool(task, seed + 100000, count, seen)
    inputs = [item[-1] for item in feedback + hidden]
    expected = execute(ref, inputs)
    for i, (label, old, new, hint) in enumerate(MUTATIONS[task]):
        exe = build(task, i)
        actual = execute(exe, inputs)
        bad = [j for j in range(len(inputs)) if expected[j] != actual[j]]
        if not bad or bad[0] >= count:
            raise RuntimeError(f"No feedback witness: {task}/{i}")
        j = bad[0]
        witness, arg, rows, raw = feedback[j]

        @lru_cache(maxsize=None)
        def compare(text):
            return execute(ref, [text])[0], execute(exe, [text])[0]

        def fails(trial):
            a, b = compare(render(task, arg, trial))
            return a != b

        reduced = reduce_rows(task, rows, fails)
        small = render(task, arg, reduced)
        right, wrong = compare(small)
        if right == wrong or compare(raw) != (expected[j], actual[j]):
            raise RuntimeError("Witness replay failed")
        print(task, i, len(rows), "->", len(reduced), flush=True)
        yield dict(task=task, index=i, label=label, hint=hint, old=old, new=new,
                   seed=seed, count=count, witness=witness, raw=raw, small=small,
                   expected=right, actual=wrong, raw_expected=expected[j], raw_actual=actual[j],
                   feedback_failures=sum(k < count for k in bad),
                   hidden_failures=sum(k >= count for k in bad),
                   sha256=hashlib.sha256(candidate(task, i).encode()).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--count", type=int, default=256)
    args = parser.parse_args()
    if not 1 <= args.count <= 10000:
        parser.error("count must be between 1 and 10000")
    rows = [r for task in MUTATIONS for r in benchmark(task, args.seed, args.count)]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "cases.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "verified cases")


if __name__ == "__main__":
    main()
