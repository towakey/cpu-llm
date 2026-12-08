# batch-1 CPU cost of PyTorch dynamic int8 linear at the shapes used by the base model
import json
import os
import time
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/quantization_cost.json")
torch.set_num_threads(int(os.environ.get("TORCH_THREADS", "8")))


def bench(fn, reps=1000):
    fn()
    times = []
    for _ in range(reps):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1e6)
    times.sort()
    return times[len(times) // 2]


def main():
    rows = []
    for name, in_dim, out_dim in [
        ("proj96", 96, 96),
        ("swiglu_up", 96, 256),
        ("swiglu_fused_up", 96, 512),
        ("head", 96, 640),
    ]:
        x = torch.randn(1, 1, in_dim)
        weight = torch.randn(out_dim, in_dim)
        fp32_linear = torch.nn.Linear(in_dim, out_dim, bias=False)
        with torch.no_grad():
            fp32_linear.weight.copy_(weight)
        int8_linear = torch.ao.quantization.quantize_dynamic(fp32_linear, dtype=torch.qint8)
        fp32_us = bench(lambda: F.linear(x, weight))
        int8_us = bench(lambda: int8_linear(x))
        rows.append({
            "name": name,
            "in_dim": in_dim,
            "out_dim": out_dim,
            "fp32_us": round(fp32_us, 1),
            "dynamic_int8_us": round(int8_us, 1),
            "int8_over_fp32": round(int8_us / fp32_us, 2),
        })
        print(name, rows[-1], flush=True)
    RESULT.write_text(json.dumps({"threads": torch.get_num_threads(), "rows": rows}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
