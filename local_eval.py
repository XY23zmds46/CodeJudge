"""Batched local inference, sharing the actual CodeJudge prompts and grading protocol."""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from cases import load
from review import review

SIZES = ("0.5B", "1.5B", "3B", "7B", "14B")
GROUPS = ("direct", "verdict", "raw", "small", "agent")


def jobs(rows, phase):
    controls = [dict(task=t, index=None) for t in sorted({r["task"] for r in rows})]
    for mode in GROUPS[:1] if phase == "pilot" else GROUPS:
        for row in rows + (controls if mode == GROUPS[0] else []):
            yield row, mode


class NextRound(Exception):
    pass


def evaluate(rows, batch, generate):
    """Replay prior turns through review(), collecting the next requests into a batch."""
    traces = [[] for _ in batch]
    done = {}
    while len(done) != len(batch):
        pending = {}
        for i, (row, mode) in enumerate(batch):
            if i in done:
                continue
            replay = iter(traces[i])

            def step(messages):
                event = next(replay, None)
                if event is None:
                    pending[i] = messages
                    raise NextRound
                return event

            try:
                done[i] = review(rows, row, mode, step)
            except NextRound:
                pass
        if pending:
            events = generate(list(pending.values()))
            for idx, event in zip(pending, events, strict=True):
                traces[idx].append(event)
    return [done[i] for i in range(len(batch))]


def backend(path, name, cap):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16,
            device_map={"": 0}, use_safetensors=True, local_files_only=True).eval()

    @torch.inference_mode()
    def generate(dialogs):
        texts = [tok.apply_chat_template(d, tokenize=False, add_generation_prompt=True)
                 for d in dialogs]
        inputs = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        counts = inputs.attention_mask.sum(dim=1).tolist()
        ids = model.generate(**inputs, max_new_tokens=cap, do_sample=False,
                             temperature=None, top_p=None, top_k=None,
                             pad_token_id=tok.pad_token_id)
        eos = model.generation_config.eos_token_id
        stops = set(eos if isinstance(eos, list) else [eos])
        events = []
        for n, seq in zip(counts, ids[:, inputs.input_ids.shape[1]:].tolist()):
            end = next((j+1 for j, x in enumerate(seq) if x in stops), None)
            tokens = seq[:end]
            events.append(dict(text=tok.decode(tokens, skip_special_tokens=True),
                          usage=dict(prompt_tokens=n, completion_tokens=len(tokens)),
                          finish="stop" if end else "length", model=name))
        return events
    return generate


def key(row, mode):
    index = row["index"] if row["index"] is not None else "control"
    return f"{row['task']}_{index}_{mode}"


def run(args):
    import torch
    name = f"Qwen/Qwen2.5-Coder-{args.size}-Instruct"
    rows = load()
    root = Path(__file__).resolve().parent
    digest = hashlib.sha256()
    for file in ["review.py", "local_eval.py", "cases.py", "results/cases.jsonl",
                 *sorted(root.glob("tasks/*/problem.md"))]:
        digest.update((root/file).read_bytes())
    digest.update((args.path/"config.json").read_bytes())
    folder = args.output / f"{args.size}-{args.tokens}-{digest.hexdigest()[:12]}"
    folder.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(rows, args.phase) if not (folder/(key(*j)+".json")).exists()]
    if not todo:
        print("already complete", folder)
        return
    print(name, "remaining", len(todo), "output", folder)
    generate = backend(args.path, name, args.tokens)
    batch_size = args.batch
    start = time.monotonic()
    pos = 0
    while pos < len(todo):
        batch = todo[pos:pos+batch_size]
        try:
            results = evaluate(rows, batch, generate)
        except torch.cuda.OutOfMemoryError:
            if batch_size == 1:
                raise
            batch_size //= 2
            print("reducing batch to", batch_size)
            torch.cuda.empty_cache()
            continue
        for job, rec in zip(batch, results, strict=True):
            if "error" in rec:
                raise RuntimeError(rec["error"])
            dest = folder/(key(*job)+".json")
            tmp = dest.with_suffix(".tmp")
            with tmp.open("w", encoding="utf-8") as f:
                json.dump(rec, f, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(dest)
        pos += len(batch)
        print(name, pos, "/", len(todo), "elapsed", round(time.monotonic()-start, 1),
              "peak GiB", round(torch.cuda.max_memory_allocated()/1024**3, 2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("size", choices=SIZES)
    p.add_argument("path", type=Path)
    p.add_argument("--phase", choices=["pilot", "full"], default="pilot")
    p.add_argument("--tokens", type=int, default=384)
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--output", type=Path, default=Path("build/local"))
    args = p.parse_args()
    if min(args.batch, args.tokens) <= 0:
        p.error("positive batch and token cap required")
    run(args)
