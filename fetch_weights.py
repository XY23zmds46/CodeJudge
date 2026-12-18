"""Resumable ModelScope range download. Validate complete files before use."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import sys
import time
from pathlib import Path
import requests


def get(url, start, end, size, path):
    if path.exists() and path.stat().st_size == end-start+1:
        return
    for attempt in range(4):
        try:
            with requests.get(url, headers={"Range":f"bytes={start}-{end}"},
                              stream=True, timeout=45) as res:
                res.raise_for_status()
                if res.status_code == 206:
                    if res.headers["Content-Range"] != f"bytes {start}-{end}/{size}":
                        raise ValueError("range mismatch")
                elif end-start+1 != size:
                    raise ValueError("no range support")
                with path.with_suffix(".tmp").open("wb") as f:
                    for data in res.iter_content(1024*256):
                        f.write(data)
            tmp = path.with_suffix(".tmp")
            if tmp.stat().st_size != end-start+1:
                raise ValueError("short response")
            tmp.replace(path)
            return
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def download(size, folder):
    base = f"https://www.modelscope.cn/api/v1/models/Qwen/Qwen2.5-Coder-{size}-Instruct/repo"
    res = requests.get(base+"/files?Revision=master&Recursive=true", timeout=30)
    res.raise_for_status()
    files = [f for f in res.json()["Data"]["Files"] if f["Name"] == f["Path"]
             and f["Name"].endswith((".safetensors", ".json", "merges.txt", ".jinja"))]
    if not any(f["Name"].endswith(".safetensors") for f in files):
        raise ValueError("no weights")
    folder.mkdir(parents=True, exist_ok=True)
    chunk = 16*1024**2
    for info in sorted(files, key=lambda f: -f["Size"]):
        name, n, digest = info["Name"], info["Size"], info["Sha256"]
        target = folder/name
        if target.exists() and hashlib.file_digest(target.open("rb"),"sha256").hexdigest() == digest:
            continue
        parts = folder/(".parts-"+digest)
        parts.mkdir(exist_ok=True)
        url = base+"?Revision=master&FilePath="+name
        starts = list(range(0,n,chunk))
        print(size, name, n, flush=True)
        with ThreadPoolExecutor(max_workers=16) as pool:
            futures = [pool.submit(get, url, a, min(a+chunk,n)-1, n, parts/f"{a}.part")
                       for a in starts]
            for task in futures:
                task.result()
        sha = hashlib.sha256()
        tmp = target.with_suffix(".assembling")
        with tmp.open("wb") as out:
            for a in starts:
                data = (parts/f"{a}.part").read_bytes()
                sha.update(data)
                out.write(data)
        if sha.hexdigest() != digest:
            raise ValueError("SHA256 mismatch")
        tmp.replace(target)
        for a in starts:
            (parts/f"{a}.part").unlink()
        parts.rmdir()
    (folder/".ready").touch()


if __name__ == "__main__":
    download(sys.argv[1], Path(sys.argv[2]))
