# microbench decomposition of free-form decode cost at wiki300 scale (n=11618)
# result: memory scan is ~1.9ms of ~7.7ms/token; layout-optimizable share is small
import time

import torch

torch.set_num_threads(8)


def bench(fn, reps=200):
    fn()
    times = []
    for _ in range(reps):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1e6)
    times.sort()
    return times[len(times) // 2]


def main():
    n, kdim, hidden = 11618, 1322, 32
    keys = torch.randn(1, n, kdim)
    query = torch.randn(1, 1, kdim)
    sparse_query = torch.zeros(1290)
    sparse_query[:6] = 1.0
    nonzero = (sparse_query != 0).nonzero(as_tuple=True)[0]

    rows = {}
    rows["hidden_bmm_strided_us"] = round(bench(lambda: torch.bmm(query[..., :hidden], keys[..., :hidden].transpose(1, 2))), 1)
    pretransposed = keys[0, :, :hidden].t().contiguous().unsqueeze(0)
    rows["hidden_bmm_pretransposed_us"] = round(bench(lambda: torch.bmm(query[:, :, :hidden], pretransposed)), 1)
    rows["sparse_gather_strided_us"] = round(bench(lambda: (keys[0, :, hidden + nonzero] * sparse_query[nonzero]).sum(dim=-1)), 1)
    values = torch.randn(1, n, 64)
    weights = torch.softmax(torch.randn(1, 1, n), dim=-1)
    rows["value_bmm_us"] = round(bench(lambda: torch.bmm(weights, values)), 1)
    rows["softmax_us"] = round(bench(lambda: torch.softmax(torch.randn(1, 1, n), dim=-1)), 1)
    for key, value in rows.items():
        print(key, value)


if __name__ == "__main__":
    main()
