"""Knowledge fluency probe: in-set (trained) vs out-set (held-out) topic recall.

Measures whether knowledge-chain training teaches parametric factual recall (in-set)
and/or generalizes the QA form to untrained topics (out-set). Compare across checkpoints
via CHECKPOINT env. Deterministic: same 10+10 topics every run (seed 1337 reconstruction).
"""
import json
import os
import random
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_width256_doc1500_seed1337.pt")

knowledge = json.loads((ROOT / "hermes_knowledge.json").read_text(encoding="utf-8"))
topics = sorted(knowledge.keys())
rng = random.Random(1337)
shuffled = list(topics)
rng.shuffle(shuffled)
va_topics = shuffled[:300]
in_set = va_topics[:10]
out_set = [t for t in shuffled[300:600] if t not in va_topics][:10]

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
model.load_state_dict(checkpoint["model_state"], strict=False)
model.eval()


def encode(text):
    from tokutil import encode as byte_aware_encode
    return byte_aware_encode(text, stoi)


def decode(ids):
    return "".join(itos[i] for i in ids)


import tokutil
def freeform(prompt, max_tokens=60):
    ids = tokutil.encode("ユーザー: " + prompt + "\n応答: ", stoi)
    output = []
    for _ in range(max_tokens):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, update_memory=False)
        next_id = int(torch.argmax(logits[0, -1]))
        if next_id == stoi["◆"]:
            break
        output.append(next_id)
        ids.append(next_id)
    return tokutil.decode(output, itos).strip()


report = {"checkpoint": str(CHECKPOINT), "in_set": {}, "out_set": {}}
for topic in in_set:
    report["in_set"][topic] = {
        "expected": knowledge[topic][0],
        "towa": freeform(topic + "とは何ですか"),
        "plain": freeform(topic + "は？"),
    }
for topic in out_set:
    report["out_set"][topic] = {
        "expected": knowledge[topic][0],
        "towa": freeform(topic + "とは何ですか"),
    }
print(json.dumps(report, ensure_ascii=False, indent=1))
