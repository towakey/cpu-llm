import json
import os
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import arch_compare as ac

ROOT = Path(__file__).parent
SEED = int(os.environ.get("SEED", "1337"))
RESULT_PATH = ROOT / os.environ.get("RESULT", f"arch_copy_results_seed{SEED}.json")
COPY_LEN = int(os.environ.get("COPY_LEN", "24"))
BATCH_SIZE = 8
MAX_ITERS = 1000
EVAL_BATCHES = 100
LR = 1e-3
DEVICE = "cpu"


def copy_batch(vocab_size):
    base = torch.randint(1, vocab_size, (BATCH_SIZE, ac.BLOCK_SIZE + 1), device=DEVICE)
    source = base[:, :COPY_LEN].clone()
    base[:, COPY_LEN] = 0
    base[:, COPY_LEN + 1:2 * COPY_LEN + 1] = source
    x = base[:, :-1]
    y = base[:, 1:]
    start = COPY_LEN
    end = 2 * COPY_LEN
    return x, y, start, end


def copy_loss(model, x, y, start, end):
    logits = model(x)
    pred = logits[:, start:end].reshape(-1, logits.size(-1))
    target = y[:, start:end].reshape(-1)
    return F.cross_entropy(pred, target)


@torch.no_grad()
def evaluate_copy(model, vocab_size):
    model.eval()
    losses = []
    correct = 0
    total = 0
    for _ in range(EVAL_BATCHES):
        x, y, start, end = copy_batch(vocab_size)
        logits = model(x)
        pred_flat = logits[:, start:end].reshape(-1, logits.size(-1))
        target_flat = y[:, start:end].reshape(-1)
        losses.append(F.cross_entropy(pred_flat, target_flat).item())
        pred = logits[:, start:end].argmax(dim=-1)
        correct += (pred == y[:, start:end]).sum().item()
        total += pred.numel()
    model.train()
    return sum(losses) / len(losses), correct / total


def train_copy(name, cls, vocab_size):
    torch.manual_seed(SEED)
    model = cls(vocab_size).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    start_time = time.time()
    final_loss = None
    for _ in range(MAX_ITERS):
        x, y, start, end = copy_batch(vocab_size)
        loss = copy_loss(model, x, y, start, end)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        final_loss = loss.item()
    elapsed = time.time() - start_time
    eval_loss, accuracy = evaluate_copy(model, vocab_size)
    return {
        "name": name,
        "params": ac.count_params(model),
        "final_batch_loss": final_loss,
        "copy_loss": eval_loss,
        "copy_accuracy": accuracy,
        "elapsed_sec": elapsed,
        "sec_per_iter": elapsed / MAX_ITERS,
    }


def main():
    _, _, meta = ac.load_data()
    vocab_size = meta["vocab_size"]
    models = [
        ("modern_transformer", ac.TinyModernTransformer),
        ("mamba_lite", ac.TinyMambaLite),
        ("hyena_lite", ac.TinyHyenaLite),
        ("lfm_conv_only", ac.TinyLFMConvOnly),
        ("lfm_hybrid_last", lambda vocab_size: ac.TinyLFMHybrid(vocab_size, attention_pos=2)),
        ("lfm_conv_k8", lambda vocab_size: ac.TinyLFMConvOnly(vocab_size, kernel_size=8)),
        ("lfm_conv_k15", lambda vocab_size: ac.TinyLFMConvOnly(vocab_size, kernel_size=15)),
        ("lfm_conv_wavenet", ac.TinyLFMConvWaveNet),
        ("multiscale_conv_experiment", ac.TinyMultiScaleConv),
        ("lfm_conv_lite_gqa", ac.TinyLFMLiteGQAHybrid),
        ("lfm_conv3_lite_gqa", ac.TinyLFMConv3LiteGQAHybrid),
    ]
    selected = os.environ.get("MODELS")
    if selected:
        wanted = set(selected.split(","))
        models = [(name, cls) for name, cls in models if name in wanted]
    results = []
    for name, cls in models:
        print(f"copy-training {name}...", flush=True)
        result = train_copy(name, cls, vocab_size)
        results.append(result)
        print(json.dumps(result, indent=2), flush=True)
    output = {
        "config": {
            "block_size": ac.BLOCK_SIZE,
            "copy_len": COPY_LEN,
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
