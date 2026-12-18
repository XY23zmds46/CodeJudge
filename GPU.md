# Local Qwen code review

The rental launcher targets Linux, Python 3.11, PyTorch 2.6.0+cu124, Transformers 4.51.3, Accelerate 1.6.0 and a dedicated 48 GB GPU. It does not use Kimi credentials. Do not put SSH keys, model credentials, or private tasks in this folder.

## Run

The launcher assumes the repository lives in /data/codejudge and a virtual environment exists at /data/cjenv. Run from the repository root. The smoke test writes and verifies 40 GiB of data then checks repeated BF16 matrix products for one minute. Run it only on a dedicated, idle GPU. It is a short test, not a hardware warranty.

```bash
python -u gpu_check.py > gpu.log 2>&1
nohup bash gpu_run.sh > run.log 2>&1 < /dev/null &
tail -f run.log
```

The runner downloads Qwen2.5-Coder-Instruct sizes 0.5B, 1.5B, 3B, 7B and 14B from ModelScope. Each file is checked against its SHA-256 before the model is marked ready. Only safetensors weights are used. Two download queues run concurrently. A single model is loaded on CUDA at a time. No inference server or extra network port is required.

To use pre-downloaded weights instead, run a single command with the correct model path:

```bash
python local_eval.py 0.5B /data/models/0.5B --phase pilot --batch 12
python local_eval.py 0.5B /data/models/0.5B --phase full --batch 12
python local_report.py build/local
python local_report.py build/local --audit
```

## What is measured

Pilot covers 25 blind reviews plus five clean controls. Full adds verdicts, original and reduced counterexamples, and optional feedback tools. Each model has 130 records.

Generation is greedy with BF16 weights, left padding and up to 384 new tokens per turn. The Kimi baseline used a different API, generation configuration and token budget. Check the number of truncated responses before comparing models. Count invalid edits separately from incorrect accepted programs. Exact restoration is stricter than passing tests. Never execute arbitrary generated patches on the host.

## Recovery

Completed batches are saved under build/local as individual JSON files via an atomic rename. Restart with the same code, input files and model directory to skip existing cases. Use a new output directory when changing weights or inference settings. A smaller batch is tried on CUDA out-of-memory. Model downloads can resume from previously verified files and complete chunks. Inspect download.log, first.log and run.log before relaunching. Do not release the instance until results have been copied and verified. The launcher never powers down the rented GPU.
