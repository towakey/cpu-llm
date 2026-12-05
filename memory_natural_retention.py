"""Can CPUDeltaLM's memory retain information from natural text?

Experiment: passage re-perplexity.
- First read:  feed windows of a wiki passage with update_memory=True, measure LM loss.
- Second read: reset position context but CARRY the memory state, re-feed the same
  passage, measure loss again.
- If memory retains usable information from natural text, second-read loss < first-read.

Controls:
- memory-off second read: isolates the memory contribution (any drop here would be
  in-context artifact, though contexts are independent windows so should be ~equal).
- different-passage second read: tests specificity (interference should give no gain).
"""
import json
import random
import sys

import torch
import torch.nn.functional as F

from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM

torch.set_num_threads(8)
random.seed(0)
torch.manual_seed(0)

CKPT = sys.argv[1] if len(sys.argv) > 1 else "checkpoints/cpu_delta_japanese_wiki_iter9.pt"
BLOCK = 64
N_WINDOWS = 8  # passage = 8 consecutive windows (512 tokens)

ckpt = torch.load(CKPT, weights_only=False, map_location="cpu")
cfg = CPUDeltaConfig(**{k: v for k, v in ckpt["config"].items() if k in CPUDeltaConfig.__dataclass_fields__})
model = CPUDeltaLM(cfg)
model.load_state_dict(ckpt["model_state"])
model.eval()

train_chunks = torch.load("data/wiki_pretrain/train_chunks.pt", weights_only=False)


def read_passage(windows, memory=None, update_memory=True):
    """Feed windows sequentially, carrying memory across them. Return (mean_loss, memory)."""
    losses = []
    mem = memory
    for ids in windows:
        x = torch.tensor([ids[:-1]], dtype=torch.long)
        y = torch.tensor([ids[1:]], dtype=torch.long)
        with torch.no_grad():
            logits, mem = model(x, memory_state=mem, update_memory=update_memory, return_memory_state=True)
            losses.append(F.cross_entropy(logits.view(-1, logits.size(-1)), y.view(-1)).item())
    return sum(losses) / len(losses), mem


rows = []
for trial in range(6):
    # pick an article long enough, take consecutive windows from it
    while True:
        art = random.choice(train_chunks)
        if len(art) >= (BLOCK + 1) * N_WINDOWS + 2:
            break
    start = random.randint(0, len(art) - (BLOCK + 1) * N_WINDOWS - 1)
    passage = [art[start + i * (BLOCK + 1): start + (i + 1) * (BLOCK + 1)] for i in range(N_WINDOWS)]
    # windows must be exactly BLOCK+1 tokens
    passage = [w for w in passage if len(w) == BLOCK + 1]
    if len(passage) < N_WINDOWS:
        continue

    # other passage from a different article
    while True:
        art2 = random.choice(train_chunks)
        if len(art2) >= (BLOCK + 1) * N_WINDOWS + 2 and art2 is not art:
            break
    start2 = random.randint(0, len(art2) - (BLOCK + 1) * N_WINDOWS - 1)
    other = [art2[start2 + i * (BLOCK + 1): start2 + (i + 1) * (BLOCK + 1)] for i in range(N_WINDOWS)]
    other = [w for w in other if len(w) == BLOCK + 1]

    # first read: fresh memory, updates on
    first_loss, mem_after = read_passage(passage)

    # second read same passage: carry memory
    second_loss_mem, _ = read_passage(passage, memory=mem_after)

    # second read without memory benefit (fresh memory)
    second_loss_nomem, _ = read_passage(passage, memory=None)

    # specificity: read OTHER passage with the memory earned from the first passage
    other_loss_mem, _ = read_passage(other, memory=mem_after)
    other_loss_fresh, _ = read_passage(other, memory=None)

    rows.append({
        "first": round(first_loss, 3),
        "second_with_mem": round(second_loss_mem, 3),
        "second_fresh_mem": round(second_loss_nomem, 3),
        "other_with_mem": round(other_loss_mem, 3),
        "other_fresh_mem": round(other_loss_fresh, 3),
        "mem_gain": round(first_loss - second_loss_mem, 3),
        "other_delta": round(other_loss_fresh - other_loss_mem, 3),
    })
    print(json.dumps(rows[-1], ensure_ascii=False), flush=True)

if rows:
    avg = {k: round(sum(r[k] for r in rows) / len(rows), 3) for k in rows[0]}
    print("AVERAGES:", json.dumps(avg, ensure_ascii=False))
    out = {"checkpoint": CKPT, "rows": rows, "averages": avg,
           "n_windows": N_WINDOWS, "block": BLOCK}
    with open("results/memory_natural_retention.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("saved results/memory_natural_retention.json")
