# training speed probe: measure per-loss-type iteration time on a device (research-log #93)
# usage: same arch env vars as train_japanese_instruction.py, plus TRAIN_DEVICE=cpu|cuda
import json
import os
import pickle
import random
import time
from pathlib import Path

import torch

ROOT = Path(__file__).parent
import arch_compare as ac
import train_japanese_instruction as tj

ITERS = int(os.environ.get("PROBE_ITERS", "30"))
WARMUP = int(os.environ.get("PROBE_WARMUP", "5"))
DEVICE = tj.DEVICE


def build_model():
    data_dir = ROOT / os.environ.get("DATA_DIR", "data/japanese_char")
    with open(data_dir / "meta.pkl", "rb") as f:
        meta = pickle.load(f)
    model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"], memory_dim=tj.MEMORY_DIM, alpha_scale=0.001, theta_scale=0.2,
        adaptive=True, token_key=tj.TOKEN_KEY, memory_after_attention=tj.MEMORY_AFTER_ATTENTION,
        ngram_key=tj.NGRAM_KEY, trigram_key=tj.TRIGRAM_KEY, token_value=tj.TOKEN_VALUE,
        sparse_key=tj.SPARSE_KEY, random_key_dim=tj.RANDOM_KEY_DIM, multiscale_key=tj.MULTISCALE_KEY,
        sparse_order=tj.SPARSE_ORDER, hybrid_key=tj.HYBRID_KEY, repeat_key=tj.REPEAT_KEY,
        copy_dim=tj.COPY_DIM, context_key=tj.CONTEXT_KEY, length_key=tj.LENGTH_KEY,
        token_lengths=[len(meta["itos"][i]) for i in range(meta["vocab_size"])],
        copy_cache=tj.COPY_CACHE, cache_gate=tj.CACHE_GATE, hidden_key=tj.HIDDEN_KEY,
        hidden_key_dim=tj.HIDDEN_KEY_DIM or None, split_key_score=tj.SPLIT_KEY_SCORE,
        memory_kind=tj.MEMORY_KIND,
    )
    if tj.INIT_CHECKPOINT:
        source = torch.load(ROOT / tj.INIT_CHECKPOINT, map_location="cpu", weights_only=False)
        current = model.state_dict()
        compatible = {k: v for k, v in source["model_state"].items() if k in current and current[k].shape == v.shape}
        model.load_state_dict(compatible, strict=False)
        print(f"chain init: {len(compatible)}/{len(current)} tensors", flush=True)
    model = model.to(DEVICE)
    for block in model.blocks:
        if hasattr(block, "copy_token_embedding_weight"):
            block.copy_token_embedding_weight = model.tok_emb.weight.detach()
    if DEVICE != "cpu":
        import arch_assoc_test as at
        at.DEVICE = DEVICE
        ac.DEVICE = DEVICE
    return model, meta


def sync():
    if DEVICE.startswith("cuda"):
        torch.cuda.synchronize()


def time_loss(name, loss_fn, model, opt):
    # warmup
    for _ in range(WARMUP):
        loss = loss_fn()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    sync()
    start = time.perf_counter()
    losses = []
    for _ in range(ITERS):
        loss = loss_fn()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        losses.append(loss.item())
    sync()
    elapsed = time.perf_counter() - start
    ms_per_iter = elapsed / ITERS * 1000
    print(f"{name}: {ms_per_iter:.1f} ms/iter ({1000 / ms_per_iter:.2f} it/s) loss~{sum(losses) / len(losses):.3f}", flush=True)
    return {"ms_per_iter": ms_per_iter, "iters": ITERS, "mean_loss": sum(losses) / len(losses)}


def main():
    random.seed(tj.SEED)
    torch.manual_seed(tj.SEED)
    model, meta = build_model()
    model.train()
    data_dir = ROOT / os.environ.get("DATA_DIR", "data/japanese_char")
    examples = json.loads((data_dir / "examples.json").read_text(encoding="utf-8"))
    episodes = [text for text in examples if text.count("応答: ") == 2]
    single_examples = [text for text in examples if text.count("応答: ") == 1]
    single_examples += [tj.split_episode(text)[0] for text in episodes]
    stoi = meta["stoi"]
    opt = torch.optim.AdamW(model.parameters(), lr=tj.LR)
    out = {"device": DEVICE, "torch": torch.__version__}
    if DEVICE.startswith("cuda"):
        out["gpu"] = torch.cuda.get_device_name(0)
    out["instruction"] = time_loss("instruction", lambda: tj.instruction_loss(model, single_examples, stoi), model, opt)
    out["episodic"] = time_loss("episodic", lambda: tj.meta_episodic_memory_loss(model, episodes, stoi), model, opt)
    out["distractor"] = time_loss("distractor", lambda: tj.distractor_instruction_loss(model, single_examples, stoi), model, opt)
    if os.environ.get("PROBE_WIKI", "1") == "1":
        out["wiki_lm"] = time_loss("wiki_lm", lambda: tj.wiki_lm_loss(model, stoi), model, opt)
    result_path = ROOT / os.environ.get("PROBE_RESULT", f"results/train_speed_{DEVICE.replace(':', '_')}.json")
    result_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: (round(v["ms_per_iter"], 1) if isinstance(v, dict) else v) for k, v in out.items()}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
