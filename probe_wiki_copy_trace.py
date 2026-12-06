# diagnostic: trace copy-cache retrieval while recalling one crowded wiki fact
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms
import tokutil
from ingest_wiki_facts import parse_topics

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")
TARGET = os.environ.get("TARGET", "テレビ")
TOPICS = int(os.environ.get("WIKI_TOPICS", "20"))

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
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

topics = parse_topics(TOPICS)
state = None
for topic, aspects in topics.items():
    value = "と".join(aspects)
    state = ms.update(model, f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n", stoi, state)

keys, values, valid, cache_token_ids = state[0][1]
print({"entries": int(valid[0].sum()), "slots": len(cache_token_ids[0]), "target": TARGET, "expected": "と".join(topics[TARGET]) + "です。"})
block.copy_debug = []
block.chain_prev_batched = None
ids = ms.encode(f"ユーザー: 好きな{TARGET}は？\n応答: ", stoi)
block.copy_episode_bias = ac.prompt_episode_bias(state, ids, stoi.get("◆"), float(os.environ.get("COPY_EPISODE_PROMPT_BOOST", "0")))
block.copy_direct_byte_token_ids = ac.byte_token_ids(itos)
generated = []
with torch.no_grad():
    for step in range(120):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        before_chain = getattr(block, "chain_prev_batched", None)
        logits = model(x, memory_state=state, update_memory=False)
        next_id = int(torch.argmax(logits[0, -1]))
        if len(block.copy_debug) > step:
            _t, scores, weights = block.copy_debug[-1]
            top_w, top_i = weights[1:].max(dim=0)
            entry = int(top_i)
            parts = getattr(block, "copy_score_parts_last", (None, None))
            lo = max(0, entry - 3)
            hi = min(len(cache_token_ids[0]), entry + 5)
            context_ids = cache_token_ids[0, lo:hi].tolist()
            print({
                "step": step, "token": itos[next_id], "entry": entry, "weight": round(float(top_w), 4),
                "stored": itos[int(cache_token_ids[0, entry])] if int(cache_token_ids[0, entry]) >= 0 else None,
                "hidden": round(parts[0], 3), "sparse": round(parts[1], 3),
                "chain_before": before_chain, "chain_after": getattr(block, "chain_prev_batched", None),
                "near": repr(tokutil.decode(context_ids, itos)), "near_range": [lo, hi],
            })
            if step == int(os.environ.get("TRACE_STEP", "0")) and hasattr(block, "copy_query_last"):
                query = block.copy_query_last
                hidden_dim = block.hidden_key_dim
                top_values, top_indices = weights[1:].topk(min(5, weights.numel() - 1))
                candidates = []
                for score, index in zip(top_values.tolist(), top_indices.tolist()):
                    key = keys[0, index]
                    candidates.append({
                        "entry": int(index), "weight": round(score, 4),
                        "stored": itos[int(cache_token_ids[0, index])] if int(cache_token_ids[0, index]) >= 0 else None,
                        "hidden": round(float((query[:hidden_dim] @ key[:hidden_dim]).item()), 3),
                        "sparse": round(float((query[hidden_dim:] @ key[hidden_dim:]).item()), 3),
                    })
                print("top_candidates", candidates)
                trace_entry = int(os.environ.get("TRACE_ENTRY", "673"))
                print("trace_entry", {"entry": trace_entry, "weight": round(float(weights[trace_entry + 1]), 6), "score": round(float(scores[trace_entry + 1]), 3), "stored": itos[int(cache_token_ids[0, trace_entry])]})
        if next_id == stoi["◆"]:
            break
        generated.append(next_id)
        ids.append(next_id)
print("actual:", repr(tokutil.decode(generated, itos).strip()))
