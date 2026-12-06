# diagnostic: copy-cache confidence during ordinary fixed responses after fact writes
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms
from test_memory_interference import FACTS, fact

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")
PROMPT = os.environ.get("PROMPT", "こんにちは")
COUNT = int(os.environ.get("COUNT", "2"))

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
model = ac.TinyConvGqaNextMemory(
    meta["vocab_size"], memory_dim=checkpoint.get("memory_dim", 32),
    alpha_scale=checkpoint.get("alpha_scale", 0.001), theta_scale=checkpoint.get("theta_scale", 0.2),
    adaptive=checkpoint.get("adaptive", True), token_key=checkpoint.get("token_key", False),
    memory_after_attention=checkpoint.get("memory_after_attention", False),
    ngram_key=checkpoint.get("ngram_key", False), trigram_key=checkpoint.get("trigram_key", False),
    token_value=checkpoint.get("token_value", False), sparse_key=checkpoint.get("sparse_key", False),
    random_key_dim=checkpoint.get("random_key_dim", 0), multiscale_key=checkpoint.get("multiscale_key", False),
    sparse_order=checkpoint.get("sparse_order", 2), hybrid_key=checkpoint.get("hybrid_key", False),
    repeat_key=checkpoint.get("repeat_key", False), copy_dim=checkpoint.get("copy_dim"),
    context_key=checkpoint.get("context_key", False), length_key=checkpoint.get("length_key", False),
    token_lengths=[len(itos[i]) for i in range(meta["vocab_size"])],
    copy_cache=checkpoint.get("copy_cache", False), cache_gate=checkpoint.get("cache_gate", False),
    hidden_key=checkpoint.get("hidden_key", False), hidden_key_dim=checkpoint.get("hidden_key_dim"),
    split_key_score=checkpoint.get("split_key_score", False), memory_kind=checkpoint.get("memory_kind", "fast"),
)
model.load_state_dict(checkpoint["model_state"])
for block in model.blocks:
    if hasattr(block, "copy_chain_boost"):
        block.copy_chain_boost = float(os.environ.get("COPY_CHAIN_BOOST", "2.0"))
model.eval()
block = model.blocks[4]
state = None
for kind, value in FACTS[:COUNT]:
    state = ms.update(model, fact(kind, value), stoi, state)

block.copy_debug = []
ids = ms.encode("ユーザー: " + PROMPT + "\n応答: ", stoi)
with torch.no_grad():
    for step in range(16):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        before_chain = getattr(block, "chain_prev_batched", None)
        logits = model(x, memory_state=state, update_memory=False)
        next_id = int(torch.argmax(logits[0, -1]))
        if len(block.copy_debug) > step:
            _t, scores, weights = block.copy_debug[-1]
            entry_weights = weights[1:]
            top_w, top_i = entry_weights.max(dim=0)
            parts = getattr(block, "copy_score_parts_last", None)
            print({"step": step, "token": itos[next_id], "weight": round(float(top_w), 4), "entry": int(top_i), "null": round(float(weights[0]), 4), "hidden": round(parts[0], 3) if parts else None, "sparse": round(parts[1], 3) if parts else None, "chain_before": before_chain, "chain_after": getattr(block, "chain_prev_batched", None)})
        if next_id == stoi["◆"]:
            break
        ids.append(next_id)
