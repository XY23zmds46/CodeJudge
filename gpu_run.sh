#!/bin/bash
set -eu
cd /data/codejudge
export PATH=/data/cjenv/bin:/opt/conda/bin:$PATH
export MODELSCOPE_CACHE=/data/ms-cache HF_HOME=/data/hf-cache
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS=4
mkdir -p /data/models build/local
exec 9>build/gpu.lock
flock -n 9 || exit 2
grep -q 'GPU smoke test passed' gpu.log || exit 3
sizes=(0.5B 1.5B 3B 7B 14B)
fetch() {
    for size in "$@"; do
        dir=/data/models/$size
        if test -e "$dir/.ready"; then continue; fi
        if test "$size" = "0.5B"; then
            while pgrep -f "^python -u fetch_weights.py 0.5B " >/dev/null; do sleep 3; done
        fi
        for retry in 1 2 3; do
            if test -e "$dir/.ready" || python -u fetch_weights.py "$size" "$dir"; then break; fi
            sleep 5
        done
        if ! test -e "$dir/.ready"; then touch "$dir.failed"; fi
    done
}
fetch 0.5B > first.log 2>&1 &
first=$!
fetch 1.5B 3B 7B 14B > download.log 2>&1 &
pid=$!
for phase in full; do
    for size in "${sizes[@]}"; do
        dir=/data/models/$size
        while ! test -e "$dir/.ready" && ! test -e "$dir.failed"; do
            if ! kill -0 "$pid" 2>/dev/null && ! kill -0 "$first" 2>/dev/null; then break; fi
            sleep 3
        done
        if ! test -e "$dir/.ready"; then echo "download failed: $size"; continue; fi
        echo "$(date -Is) $size $phase"
        python local_eval.py "$size" "$dir" --phase "$phase" --batch 12
    done
done
wait "$pid" "$first"
echo "$(date -Is) finished"
