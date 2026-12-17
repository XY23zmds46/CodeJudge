"""Batch smoke tests for trusted, single-file C++ tasks. No sandbox."""
import hashlib
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FLAGS = ("-std=c++17", "-O2")


@cache
def compiler():
    path = shutil.which("g++")
    if not path:
        raise FileNotFoundError("g++ not found on PATH")
    version = subprocess.check_output([path, "--version"], timeout=10)
    return path, version


def compile_cpp(source: Path, folder: Path, flags=FLAGS) -> tuple[Path, bool]:
    """Only standalone sources with system headers. Return executable and cache hit."""
    path, version = compiler()
    key = hashlib.sha256()
    for part in (path.encode(), version, repr(flags).encode(),
                 str(source.resolve()).encode(), source.read_bytes()):
        key.update(part + b"\0")
    folder.mkdir(parents=True, exist_ok=True)
    exe = folder / (key.hexdigest() + ".exe")
    if exe.is_file():
        return exe, True

    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        output = Path(tmp) / "program.exe"
        subprocess.run([path, *flags, source, "-o", output], check=True, timeout=60)
        output.replace(exe)
    return exe, False


def run_case(exe: Path, data: str, expected: str, timeout=2.0) -> str:
    try:
        result = subprocess.run(
            [exe], input=data, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return "TLE"
    if result.returncode:
        return "RE"
    return "AC" if result.stdout.split() == expected.split() else "WA"


def main() -> int:
    tasks = ROOT / "tasks"
    sources = sorted(tasks.glob("*/solution.cpp"))
    if not sources:
        raise FileNotFoundError("No task solutions found")
    sources.append(tasks / "knapsack" / "wrong.cpp")
    failures = hits = 0
    for source in sources:
        task = source.parent
        wanted = "WA" if source.name == "wrong.cpp" else "AC"
        label = source.relative_to(tasks)
        try:
            exe, hit = compile_cpp(source, ROOT / "build" / "cache")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            print(f"{label}: build failed: {error}", file=sys.stderr)
            failures += 1
            continue
        hits += hit
        data = (task / "sample.in").read_text(encoding="utf-8")
        expected = (task / "sample.out").read_text(encoding="utf-8")
        got = run_case(exe, data, expected)
        print(f"{label}: {got} (expected {wanted})")
        failures += got != wanted
    print(f"{len(sources)} checks, {failures} failures, {hits} cache hits")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
