import json
import os
import pickle
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import arch_compare as ac
import arch_assoc_test as at

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data" / "japanese_char"
SEED = int(os.environ.get("SEED", "1337"))
MAX_ITERS = int(os.environ.get("MAX_ITERS", "1000"))
ASSOC_RATIO = float(os.environ.get("ASSOC_RATIO", "0.1"))
BATCH_SIZE = 8
LR = 1e-3
RESULT_PATH = ROOT / os.environ.get("RESULT", f"results/japanese_instruction_seed{SEED}.json")
CHECKPOINT_PATH = ROOT / os.environ.get("CHECKPOINT", f"checkpoints/japanese_instruction_seed{SEED}.pt")


def encode(text, stoi):
    return [stoi[ch] for ch in text]


def batch_examples(examples, stoi):
    batch = random.sample(examples, BATCH_SIZE)
    pad = stoi["\n"]
    xs = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    ys = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    masks = torch.zeros((BATCH_SIZE, ac.BLOCK_SIZE), dtype=torch.bool)
    for row, text in enumerate(batch):
        ids = encode(text, stoi)
        prefix_end = text.index("応答: ") + len("応答: ")
        target_start = prefix_end - 1
        length = len(ids)
        xs[row, :length - 1] = torch.tensor(ids[:-1])
        ys[row, :length - 1] = torch.tensor(ids[1:])
        masks[row, target_start:length - 1] = True
    return xs, ys, masks


def instruction_loss(model, examples, stoi):
    x, y, mask = batch_examples(examples, stoi)
    logits = model(x)
    losses = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction="none")
    losses = losses.reshape(y.shape)
    return (losses * mask).sum() / mask.sum()


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    examples = json.loads((DATA_DIR / "examples.json").read_text(encoding="utf-8"))
    with open(DATA_DIR / "meta.pkl", "rb") as f:
        meta = pickle.load(f)
    model = ac.TinyConvGqaNextMemory(meta["vocab_size"], memory_dim=32, alpha_scale=0.001, theta_scale=0.2, adaptive=True)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    start = time.time()
    for step in range(MAX_ITERS):
        if torch.rand(()) < ASSOC_RATIO:
            x, y, positions = at.assoc_batch(meta["vocab_size"])
            loss = at.assoc_loss(model, x, y, positions)
        else:
            loss = instruction_loss(model, examples, meta["stoi"])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step % 500 == 0:
            print(step, loss.item(), flush=True)
    checkpoint = {
        "arch": "japanese_instruction_adaptive",
        "model_state": model.state_dict(),
        "meta": meta,
        "memory_dim": 32,
        "alpha_scale": 0.001,
        "theta_scale": 0.2,
        "adaptive": True,
    }
    torch.save(checkpoint, CHECKPOINT_PATH)
    result = {
        "arch": checkpoint["arch"],
        "params": ac.count_params(model),
        "final_loss": loss.item(),
        "elapsed_sec": time.time() - start,
        "max_iters": MAX_ITERS,
        "assoc_ratio": ASSOC_RATIO,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
