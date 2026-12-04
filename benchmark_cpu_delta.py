import json
import os
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import arch_assoc_test as at
import arch_compare as ac
import arch_copy_test as ct
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM, quantize_for_cpu
from test_persistent_memory import PAIRS, encode

ROOT = Path(__file__).parent
RESULT_PATH = ROOT / "results" / "cpu_delta_benchmark.json"
CKPT_PATH = ROOT / "checkpoints" / "cpu_delta_multitask_seed1337.pt"
SEED = int(os.environ.get("SEED", "1337"))
THREADS = int(os.environ.get("CPU_THREADS", "4"))


def median_ms(fn, warmup=5, iters=25):
    with torch.no_grad():
        for _ in range(warmup):
            fn()
        ts = []
        for _ in range(iters):
            t0 = time.perf_counter()
            fn()
            ts.append((time.perf_counter() - t0) * 1000.0)
    ts.sort()
    return ts[len(ts) // 2]


def bench_speed():
    torch.manual_seed(0)
    models = {
        "modern_transformer": ac.TinyModernTransformer(65).eval(),
        "lfm_conv3_lite_gqa": ac.TinyLFMConv3LiteGQAHybrid(65).eval(),
        "conv3_next_memory_lite_gqa": ac.TinyConvGqaNextMemory(65).eval(),
        "cpu_delta_lm": CPUDeltaLM(CPUDeltaConfig(vocab_size=65, block_size=64)).eval(),
    }
    models["cpu_delta_lm_int8"] = quantize_for_cpu(CPUDeltaLM(CPUDeltaConfig(vocab_size=65, block_size=64)).eval())

    x1 = torch.randint(0, 65, (1, 64))
    x8 = torch.randint(0, 65, (8, 64))
    prompt = list(range(1, 17))
    out = {}

    for name, model in models.items():
        row = {
            "params": sum(p.numel() for p in model.parameters()),
            "batch1_seq64_ms": round(median_ms(lambda: model(x1)), 3),
            "batch8_seq64_ms": round(median_ms(lambda: model(x8), warmup=3, iters=10), 3),
        }
        if name in ("conv3_next_memory_lite_gqa", "cpu_delta_lm", "cpu_delta_lm_int8"):
            row["batch1_seq64_readonly_ms"] = round(
                median_ms(lambda: model(x1, update_memory=False)), 3
            )
        # 60-token autoregressive decode benchmark
        with torch.no_grad():
            if hasattr(model, "generate_cached"):
                t0 = time.perf_counter()
                model.generate_cached(prompt, max_new_tokens=60, temperature=0.0, update_memory=True)
                gen_ms = (time.perf_counter() - t0) * 1000.0
                row["decode_60tok_cached_ms"] = round(gen_ms, 2)
                row["decode_60tok_cached_tps"] = round(60000.0 / gen_ms, 1)
            else:
                t0 = time.perf_counter()
                ids = list(prompt)
                for _ in range(60):
                    xx = torch.tensor([ids[-64:]], dtype=torch.long)
                    lg = model(xx)
                    ids.append(int(lg[0, -1].argmax()))
                gen_ms = (time.perf_counter() - t0) * 1000.0
                row["decode_60tok_uncached_ms"] = round(gen_ms, 2)
                row["decode_60tok_uncached_tps"] = round(60000.0 / gen_ms, 1)
        out[name] = row
    return out


@torch.no_grad()
def probe_pair(model, stoi, state, key, value):
    ids = encode("aaaaaaaaaaaaaaaa", stoi) + [0, stoi[key]]
    x = torch.tensor([ids], dtype=torch.long)
    logits = model(x, memory_state=state, update_memory=False)
    probs = torch.softmax(logits[0, -1], dim=-1)
    vid = stoi[value]
    top_id = int(probs.argmax().item())
    return {"prob": probs[vid].item(), "top1": top_id == vid, "top_id": top_id}


@torch.no_grad()
def eval_memory_protocol(model, stoi, use_surprise_gate: float | None = None):
    def commit(state, text):
        ids = encode(text, stoi)
        if use_surprise_gate is not None and hasattr(model, "commit_memory"):
            return model.commit_memory(ids, memory_state=state, surprise_threshold=use_surprise_gate, surprise_temp=0.5)
        x = torch.tensor([ids], dtype=torch.long)
        _, next_state = model(x, memory_state=state, update_memory=True, return_memory_state=True)
        return next_state

    ep1 = "".join(k + v for k, v in PAIRS)
    # 1-shot
    s1 = commit(None, ep1)
    r1 = [probe_pair(model, stoi, s1, k, v) for k, v in PAIRS]

    # 4-shot + true noise episodes (0, 1, 4, 16, 64)
    s = commit(None, ep1 * 4)
    noise = "the wind and rain upon the stones " * 2
    stages = {}
    cur = 0
    for target in [0, 1, 4, 16, 64]:
        while cur < target:
            s = commit(s, noise)
            cur += 1
        rows = [probe_pair(model, stoi, s, k, v) for k, v in PAIRS]
        stages[str(target)] = {
            "mean_prob": round(sum(r["prob"] for r in rows) / len(rows), 4),
            "top1_count": sum(r["top1"] for r in rows),
        }

    # Immediate 1-shot rewrite after 4-shot, and 1-shot rewrite after 64 noise episodes
    s_base = commit(None, ep1 * 4)
    s_rw_imm = commit(s_base, "Qa")
    rw_imm_new = probe_pair(model, stoi, s_rw_imm, "Q", "a")
    rw_imm_old = probe_pair(model, stoi, s_rw_imm, "Q", "z")

    s_rw_after = commit(s, "Qa")
    rw_after_new = probe_pair(model, stoi, s_rw_after, "Q", "a")
    rw_after_old = probe_pair(model, stoi, s_rw_after, "Q", "z")

    return {
        "one_shot": {
            "mean_prob": round(sum(r["prob"] for r in r1) / len(r1), 4),
            "top1_count": sum(r["top1"] for r in r1),
        },
        "true_noise_retention": stages,
        "one_shot_rewrite_immediate": {
            "new_prob": round(rw_imm_new["prob"], 4),
            "old_prob": round(rw_imm_old["prob"], 4),
            "new_top1": rw_imm_new["top1"],
        },
        "one_shot_rewrite_after_64_noise": {
            "new_prob": round(rw_after_new["prob"], 4),
            "old_prob": round(rw_after_old["prob"], 4),
            "new_top1": rw_after_new["top1"],
        },
    }


def bench_copy(vocab_size):
    torch.manual_seed(SEED)
    model = CPUDeltaLM(CPUDeltaConfig(vocab_size=vocab_size, block_size=ac.BLOCK_SIZE))
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    t0 = time.time()
    for _ in range(ct.MAX_ITERS):
        x, y, start, end = ct.copy_batch(vocab_size)
        loss = ct.copy_loss(model, x, y, start, end)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    elapsed = time.time() - t0
    eval_loss, acc = ct.evaluate_copy(model, vocab_size)
    return {
        "copy_loss": round(eval_loss, 4),
        "copy_accuracy": round(acc, 4),
        "ms_per_iter": round(elapsed / ct.MAX_ITERS * 1000.0, 2),
    }


def bench_shakespeare_lm(train_data, val_data, meta):
    torch.manual_seed(SEED)
    model = CPUDeltaLM(CPUDeltaConfig(vocab_size=meta["vocab_size"], block_size=ac.BLOCK_SIZE))
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    t0 = time.time()
    for _ in range(ac.MAX_ITERS + 1):
        x, y = ac.get_batch(train_data)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    elapsed = time.time() - t0
    scores = ac.evaluate(model, train_data, val_data)
    return {
        "params": ac.count_params(model),
        "train_loss": round(scores["train"], 4),
        "val_loss": round(scores["val"], 4),
        "ms_per_iter": round(elapsed / (ac.MAX_ITERS + 1) * 1000.0, 2),
    }


def bench_multitask_and_memory(train_data, val_data, meta):
    torch.manual_seed(SEED)
    cfg = CPUDeltaConfig(vocab_size=meta["vocab_size"], block_size=ac.BLOCK_SIZE)
    model = CPUDeltaLM(cfg)
    opt = torch.optim.AdamW(model.parameters(), lr=1.5e-3)
    max_iters = 1500
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max_iters, eta_min=2e-4)
    t0 = time.time()
    for step in range(max_iters):
        # Curriculum: 50% assoc early for strong fast-weight formation, then 30% to preserve LM quality
        assoc_ratio = 0.5 if step < 750 else 0.3
        if torch.rand(()) < assoc_ratio:
            x, y, pos = at.assoc_batch(meta["vocab_size"])
            loss = at.assoc_loss(model, x, y, pos)
        else:
            x, y = ac.get_batch(train_data)
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        scheduler.step()
    elapsed = time.time() - t0

    model.eval()
    lm_scores = ac.evaluate(model, train_data, val_data)
    assoc_loss, assoc_acc = at.evaluate_assoc(model, meta["vocab_size"])

    torch.save(
        {
            "arch": "cpu_delta_lm",
            "config": cfg.__dict__,
            "model_state": model.state_dict(),
            "meta": meta,
            "val_loss": lm_scores["val"],
            "assoc_accuracy": assoc_acc,
        },
        CKPT_PATH,
    )

    stoi = meta["stoi"]
    memory_eval = {
        "cpu_delta_raw_commit": eval_memory_protocol(model, stoi, use_surprise_gate=None),
        "cpu_delta_surprise_gate_3.0": eval_memory_protocol(model, stoi, use_surprise_gate=3.0),
        "cpu_delta_surprise_gate_3.5": eval_memory_protocol(model, stoi, use_surprise_gate=3.5),
    }

    # Compare against existing baseline checkpoints under identical true-noise protocol
    for label, ck_name in [
        ("existing_alpha0001_theta02", "checkpoints/conv3_next_memory_multitask_alpha0001_theta02_seed1337.pt"),
        ("existing_adaptive", "checkpoints/conv3_next_memory_multitask_adaptive_seed1337.pt"),
    ]:
        ck_path = ROOT / ck_name
        if ck_path.exists():
            ck = torch.load(ck_path, map_location="cpu", weights_only=False)
            old_m = ac.TinyConvGqaNextMemory(
                ck["meta"]["vocab_size"],
                memory_dim=ck.get("memory_dim", 32),
                alpha_scale=ck.get("alpha_scale", 0.001),
                theta_scale=ck.get("theta_scale", 0.1),
                adaptive=ck.get("adaptive", False),
            )
            old_m.load_state_dict(ck["model_state"], strict=False)
            old_m.eval()
            memory_eval[label] = eval_memory_protocol(old_m, ck["meta"]["stoi"], use_surprise_gate=None)

    return {
        "multitask": {
            "params": ac.count_params(model),
            "train_loss": round(lm_scores["train"], 4),
            "val_loss": round(lm_scores["val"], 4),
            "assoc_loss": round(assoc_loss, 4),
            "assoc_accuracy": round(assoc_acc, 4),
            "ms_per_iter": round(elapsed / max_iters * 1000.0, 2),
        },
        "memory_protocol": memory_eval,
    }


def main():
    torch.set_num_threads(THREADS)
    train_data, val_data, meta = ac.load_data()
    print("[1/4] Benchmarking CPU inference & decode speed...", flush=True)
    speed = bench_speed()
    print(json.dumps(speed, indent=2), flush=True)

    print("[2/4] Benchmarking 24-token exact copy...", flush=True)
    copy_res = bench_copy(meta["vocab_size"])
    print(json.dumps(copy_res, indent=2), flush=True)

    print("[3/4] Benchmarking Shakespeare LM (1500 iters)...", flush=True)
    lm_res = bench_shakespeare_lm(train_data, val_data, meta)
    print(json.dumps(lm_res, indent=2), flush=True)

    print("[4/4] Benchmarking Multitask + True-Noise Persistent Memory + Rewrite...", flush=True)
    mt_res = bench_multitask_and_memory(train_data, val_data, meta)
    print(json.dumps(mt_res, indent=2), flush=True)

    full = {
        "threads": THREADS,
        "seed": SEED,
        "speed": speed,
        "copy_24tok": copy_res,
        "shakespeare_lm_1500": lm_res,
        **mt_res,
    }
    RESULT_PATH.write_text(json.dumps(full, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {RESULT_PATH}", flush=True)


if __name__ == "__main__":
    main()
