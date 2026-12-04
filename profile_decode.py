"""Profile per-component cost of incremental decode for the Japanese BPE CPUDeltaLM."""
import time
from pathlib import Path

import torch

from bpe_tokenizer import SimpleBPETokenizer
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM

torch.set_num_threads(4)
ROOT = Path(__file__).parent

tok = SimpleBPETokenizer.load(ROOT / "data" / "japanese_bpe" / "tokenizer.json")
ckpt = torch.load(ROOT / "checkpoints" / "cpu_delta_japanese_bpe_seed1337.pt", map_location="cpu", weights_only=False)
cfg = CPUDeltaConfig(**ckpt["config"])
model = CPUDeltaLM(cfg)
model.load_state_dict(ckpt["model_state"])
model.eval()
print('config:', {k: ckpt['config'][k] for k in ('n_embd', 'n_conv_pre', 'n_attn_layers', 'n_mem_heads', 'mem_head_dim', 'vocab_size')})

prompt = tok.encode("ユーザー: こんにちは\n応答: ")

# warm up + measure baseline decode
with torch.no_grad():
    for _ in range(3):
        model.generate_cached(prompt, max_new_tokens=16, temperature=0.0, eos_id=tok.eos_id)
    t0 = time.perf_counter()
    n = 0
    for _ in range(10):
        g, _, _ = model.generate_cached(prompt, max_new_tokens=32, temperature=0.0, eos_id=tok.eos_id)
        n += len(g)
    dt = time.perf_counter() - t0
    print(f'baseline decode: {n / dt:.1f} tok/s')

# now instrument: time a single 1-token incremental forward, and use torch profiler for op breakdown
x1 = torch.tensor([[prompt[0]]], dtype=torch.long)
cache = model.reset_session_cache(None)
with torch.no_grad():
    xp = torch.tensor([prompt], dtype=torch.long)
    _, cache = model(xp, update_memory=True, cache=cache, return_cache=True)
    # single-step timings
    for _ in range(5):
        _, cache = model(x1, update_memory=True, cache=cache, return_cache=True)
    t0 = time.perf_counter()
    reps = 100
    for _ in range(reps):
        _, cache = model(x1, update_memory=True, cache=cache, return_cache=True)
    step_ms = (time.perf_counter() - t0) / reps * 1000
    print(f'1-token incremental forward: {step_ms:.2f} ms -> theoretical max {1000 / step_ms:.0f} tok/s')

from torch.profiler import profile, ProfilerActivity
with profile(activities=[ProfilerActivity.CPU], with_stack=False) as prof:
    with torch.no_grad():
        for _ in range(20):
            _, cache = model(x1, update_memory=True, cache=cache, return_cache=True)
print(prof.key_averages().table(sort_by="self_cpu_time_total", row_limit=12))
