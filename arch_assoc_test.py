import json
import os
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import arch_compare as ac

ROOT = Path(__file__).parent
SEED = int(os.environ.get("SEED", "1337"))
RESULT_PATH = ROOT / os.environ.get("RESULT", f"arch_assoc_results_seed{SEED}.json")
PAIR_COUNT = 8
BATCH_SIZE = 8
MAX_ITERS = int(os.environ.get("MAX_ITERS", "500"))
EVAL_BATCHES = 100
LR = 1e-3
DEVICE = "cpu"


def assoc_batch(vocab_size):
    base = torch.randint(1, vocab_size, (BATCH_SIZE, ac.BLOCK_SIZE + 1), device=DEVICE)
    keys = torch.stack([torch.randperm(vocab_size - 1, device=DEVICE)[:PAIR_COUNT] + 1 for _ in range(BATCH_SIZE)])
    values = torch.randint(1, vocab_size, (BATCH_SIZE, PAIR_COUNT), device=DEVICE)
    order = torch.argsort(torch.rand(BATCH_SIZE, PAIR_COUNT, device=DEVICE), dim=1)
    ordered_keys = torch.gather(keys, 1, order)
    ordered_values = torch.gather(values, 1, order)
    for i in range(PAIR_COUNT):
        base[:, 2 * i] = keys[:, i]
        base[:, 2 * i + 1] = values[:, i]
    base[:, 2 * PAIR_COUNT] = 0
    query_positions = []
    for j in range(PAIR_COUNT):
        pos = 2 * PAIR_COUNT + 1 + 2 * j
        base[:, pos] = ordered_keys[:, j]
        base[:, pos + 1] = ordered_values[:, j]
        query_positions.append(pos)
    x = base[:, :-1]
    y = base[:, 1:]
    return x, y, query_positions


def assoc_loss(model, x, y, positions):
    logits = model(x)
    pred = logits[:, positions].reshape(-1, logits.size(-1))
    target = y[:, positions].reshape(-1)
    return F.cross_entropy(pred, target)


@torch.no_grad()
def evaluate_assoc(model, vocab_size):
    model.eval()
    losses = []
    correct = 0
    total = 0
    for _ in range(EVAL_BATCHES):
        x, y, positions = assoc_batch(vocab_size)
        logits = model(x)
        pred_flat = logits[:, positions].reshape(-1, logits.size(-1))
        target_flat = y[:, positions].reshape(-1)
        losses.append(F.cross_entropy(pred_flat, target_flat).item())
        pred = logits[:, positions].argmax(dim=-1)
        correct += (pred == y[:, positions]).sum().item()
        total += pred.numel()
    model.train()
    return sum(losses) / len(losses), correct / total


def train_assoc(name, cls, vocab_size):
    torch.manual_seed(SEED)
    model = cls(vocab_size).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    start_time = time.time()
    final_loss = None
    for _ in range(MAX_ITERS):
        x, y, positions = assoc_batch(vocab_size)
        loss = assoc_loss(model, x, y, positions)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        final_loss = loss.item()
    elapsed = time.time() - start_time
    eval_loss, accuracy = evaluate_assoc(model, vocab_size)
    return {
        "name": name,
        "params": ac.count_params(model),
        "final_batch_loss": final_loss,
        "assoc_loss": eval_loss,
        "assoc_accuracy": accuracy,
        "elapsed_sec": elapsed,
        "sec_per_iter": elapsed / MAX_ITERS,
    }


def main():
    _, _, meta = ac.load_data()
    vocab_size = meta["vocab_size"]
    models = [
        ("modern_transformer", ac.TinyModernTransformer),
        ("lfm_conv_only", ac.TinyLFMConvOnly),
        ("lfm_conv3_lite_gqa", ac.TinyLFMConv3LiteGQAHybrid),
        ("conv3_titans_only", ac.TinyConvTitans),
        ("conv3_titans_lite_gqa", ac.TinyConvGqaTitans),
        ("conv3_next_memory_only", ac.TinyConvNextMemory),
        ("conv3_next_memory_lite_gqa", ac.TinyConvGqaNextMemory),
        ("conv3_next_memory16_lite_gqa", lambda vocab_size: ac.TinyConvGqaNextMemory(vocab_size, memory_dim=16)),
        ("conv3_next_memory64_lite_gqa", lambda vocab_size: ac.TinyConvGqaNextMemory(vocab_size, memory_dim=64)),
    ]
    selected = os.environ.get("MODELS")
    if selected:
        wanted = set(selected.split(","))
        models = [(name, cls) for name, cls in models if name in wanted]
    results = []
    for name, cls in models:
        print(f"assoc-training {name}...", flush=True)
        result = train_assoc(name, cls, vocab_size)
        results.append(result)
        print(json.dumps(result, indent=2), flush=True)
    output = {
        "config": {
            "block_size": ac.BLOCK_SIZE,
            "pair_count": PAIR_COUNT,
            "batch_size": BATCH_SIZE,
            "max_iters": MAX_ITERS,
            "lr": LR,
            "device": DEVICE,
            "seed": SEED,
        },
        "results": results,
    }
    RESULT_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {RESULT_PATH}")


if __name__ == "__main__":
    main()
