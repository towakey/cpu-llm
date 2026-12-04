import json
import os
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import arch_compare as ac
import arch_assoc_test as at

ROOT = Path(__file__).parent
SEED = int(os.environ.get("SEED", "1337"))
MAX_ITERS = int(os.environ.get("MAX_ITERS", "1500"))
ASSOC_RATIO = float(os.environ.get("ASSOC_RATIO", "0.5"))
ALPHA_SCALE = float(os.environ.get("ALPHA_SCALE", "0.001"))
THETA_SCALE = float(os.environ.get("THETA_SCALE", "0.1"))
ADAPTIVE = os.environ.get("ADAPTIVE", "0") == "1"
LR = 1e-3
RESULT_PATH = ROOT / os.environ.get("RESULT", f"results/multitask_seed{SEED}.json")
CHECKPOINT_PATH = ROOT / os.environ.get("CHECKPOINT", f"checkpoints/conv3_next_memory_multitask_seed{SEED}.pt")


def train():
    torch.manual_seed(SEED)
    train_data, val_data, meta = ac.load_data()
    model = ac.TinyConvGqaNextMemory(meta["vocab_size"], memory_dim=32, alpha_scale=ALPHA_SCALE, theta_scale=THETA_SCALE, adaptive=ADAPTIVE)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    start = time.time()
    for step in range(MAX_ITERS):
        if torch.rand(()) < ASSOC_RATIO:
            x, y, positions = at.assoc_batch(meta["vocab_size"])
            loss = at.assoc_loss(model, x, y, positions)
            kind = "assoc"
        else:
            x, y = ac.get_batch(train_data)
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            kind = "lm"
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step % 500 == 0:
            print(step, kind, loss.item(), flush=True)
    lm_scores = ac.evaluate(model, train_data, val_data)
    assoc_loss, assoc_accuracy = at.evaluate_assoc(model, meta["vocab_size"])
    elapsed = time.time() - start
    torch.save(
        {
            "arch": "conv3_next_memory_multitask",
            "model_state": model.state_dict(),
            "meta": meta,
            "val_loss": lm_scores["val"],
            "memory_dim": 32,
            "alpha_scale": ALPHA_SCALE,
            "theta_scale": THETA_SCALE,
            "adaptive": ADAPTIVE,
        },
        CHECKPOINT_PATH,
    )
    result = {
        "arch": "conv3_next_memory_multitask",
        "params": ac.count_params(model),
        "train_loss": lm_scores["train"],
        "val_loss": lm_scores["val"],
        "assoc_loss": assoc_loss,
        "assoc_accuracy": assoc_accuracy,
        "elapsed_sec": elapsed,
        "sec_per_iter": elapsed / MAX_ITERS,
        "max_iters": MAX_ITERS,
        "assoc_ratio": ASSOC_RATIO,
        "alpha_scale": ALPHA_SCALE,
        "theta_scale": THETA_SCALE,
        "adaptive": ADAPTIVE,
        "seed": SEED,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    train()
