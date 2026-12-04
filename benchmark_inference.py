import json
import time
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
RESULT_PATH = ROOT / "results/inference_benchmark.json"


def bench(model, batch=1, seq_len=ac.BLOCK_SIZE, iters=30):
    x = torch.randint(0, 65, (batch, seq_len))
    with torch.no_grad():
        for _ in range(5):
            model(x)
        times = []
        for _ in range(iters):
            start = time.perf_counter()
            model(x)
            times.append(time.perf_counter() - start)
    times.sort()
    return {
        "median_ms": times[len(times) // 2] * 1000,
        "min_ms": times[0] * 1000,
        "max_ms": times[-1] * 1000,
    }


def main():
    torch.manual_seed(0)
    models = {
        "modern_transformer": ac.TinyModernTransformer(65),
        "lfm_conv3_lite_gqa": ac.TinyLFMConv3LiteGQAHybrid(65),
        "conv3_next_memory_lite_gqa": ac.TinyConvGqaNextMemory(65),
    }
    results = {}
    for name, model in models.items():
        model.eval()
        results[name] = {
            "params": ac.count_params(model),
            "batch1_seq64": bench(model),
            "batch8_seq64": bench(model, batch=8, iters=10),
        }
        if name == "conv3_next_memory_lite_gqa":
            x = torch.randint(0, 65, (1, ac.BLOCK_SIZE))
            with torch.no_grad():
                for _ in range(5):
                    model(x, update_memory=False)
                times = []
                for _ in range(30):
                    start = time.perf_counter()
                    model(x, update_memory=False)
                    times.append(time.perf_counter() - start)
            times.sort()
            results[name]["batch1_seq64_memory_readonly"] = {"median_ms": times[len(times) // 2] * 1000}
    RESULT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
