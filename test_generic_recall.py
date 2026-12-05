# test generic statement recall: arbitrary "XはYです。" facts, queried with "Xとは？" etc.
import os
import random
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy512_mem64_v8_seed1337.pt")

FACTS = [
    ("東京", "日本の首都"),
    ("猫", "かわいい動物"),
    ("富士山", "日本一高い山"),
    ("葡萄", "紫色の果物"),
    ("熊猫", "中国の動物"),
]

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
if hasattr(model.blocks[4], "max_copy_entries"):
    model.blocks[4].max_copy_entries = 4096
model.eval()

import tokutil

def gen(prompt_ids, state):
    output = []
    ids = list(prompt_ids)
    for _ in range(40):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, memory_state=state, update_memory=ms.QUERY_UPDATE)
        next_id = int(torch.argmax(logits[0, -1]))
        if next_id == stoi["◆"]:
            break
        output.append(next_id)
        ids.append(next_id)
    return tokutil.decode(output, itos).strip()

results = []
for name, value in FACTS:
    state = None
    state = ms.update(model, "ユーザー: {0}は{1}です。\n応答: はい。◆\n".format(name, value), stoi, state)
    state = ms.update(model, "ユーザー: こんにちは\n応答: こんにちは。何を手伝いますか。◆\n", stoi, state)
    for query in ["{0}とは？".format(name), "{0}は何ですか？".format(name)]:
        ids = tokutil.encode("ユーザー: " + query + "\n応答: ", stoi)
        out = gen(ids, state)
        expected = value + "です。"
        results.append((name, query, out, expected in out))

ok = sum(1 for r in results if r[3])
print("generic recall:", ok, "/", len(results))
for name, query, out, hit in results:
    print(("OK " if hit else "NG "), name, query, "->", repr(out[:40]))
