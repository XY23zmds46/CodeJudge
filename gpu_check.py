"""Short GPU smoke test. Run only on a dedicated rented device."""
import time


def main():
    import torch
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("CUDA BF16 unavailable")
    device = torch.cuda.get_device_properties(0)
    gib = 1024**3
    print(device.name, device.total_memory/gib, torch.__version__, torch.version.cuda)
    free, total = torch.cuda.mem_get_info()
    if total < 44*gib or free < 42*gib:
        raise RuntimeError("Expected a dedicated 48 GB device with at least 42 GiB free")
    chunks = []
    start = time.monotonic()
    for i in range(40):
        chunks.append(torch.full((gib,), i+1, device="cuda", dtype=torch.uint8))
        if (i+1)%10 == 0:
            torch.cuda.synchronize()
            print("allocated GiB", i+1)
    for i, block in enumerate(chunks):
        for part in block.chunk(16):
            if not (part == i+1).all().item():
                raise RuntimeError(f"memory mismatch at GiB {i}")
    del block, chunks, part
    torch.cuda.empty_cache()
    x = torch.randn(4096, 4096, device="cuda", dtype=torch.bfloat16)
    target = x @ x.T
    if not torch.isfinite(target).all().item():
        raise RuntimeError("non-finite output")
    until = time.monotonic()+60
    while time.monotonic() < until:
        if not torch.equal(x @ x.T, target):
            raise RuntimeError("inconsistent matrix product")
    print("GPU smoke test passed", round(time.monotonic()-start, 2), "s")


if __name__ == "__main__":
    main()
