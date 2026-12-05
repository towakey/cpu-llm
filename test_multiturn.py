import json
import os
import random
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy256_mem64_varneg_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/multiturn_varneg.json")

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", False)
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
model.eval()

NOISE = [
    ("こんにちは", "こんにちは。何を手伝いますか。"),
    ("おはよう", "おはようございます。"),
    ("名前は", "私は小さな日本語モデルです。"),
    ("元気ですか", "元気です。"),
    ("ありがとう", "どういたしまして。"),
]


@torch.no_grad()
def greedy_text(prompt, state):
    ids = ms.encode(prompt, stoi)
    out = []
    for _ in range(60):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, memory_state=state, update_memory=False)
        nid = int(torch.argmax(logits[0, -1]))
        if nid == stoi.get("◆", -1):
            break
        out.append(nid)
        ids.append(nid)
    return "".join(itos[i] for i in out).strip()


random.seed(5)
chars = [ch for ch in ms.VALUE_CHARS if ch in stoi]
cases = []
for _ in range(10):
    kind = "".join(random.choice(chars) for _ in range(3))
    value = "".join(random.choice(chars) for _ in range(3))
    cases.append((kind, value))

rows = []
summary = {}
for noise_count in [0, 1, 2, 4, 8]:
    exact = 0
    for kind, value in cases:
        state = ms.update(model, f"ユーザー: 好きな{kind}は？\n応答: {value}です。◆\n", stoi, None)
        prefix = ""
        for index in range(noise_count):
            q, a = NOISE[index % len(NOISE)]
            prefix += f"ユーザー: {q}\n応答: {a}\n"
        prompt = prefix + f"ユーザー: 好きな{kind}は？\n応答: "
        actual = greedy_text(prompt, state)
        good = actual == f"{value}です。"
        exact += good
        rows.append({"noise": noise_count, "expected": f"{value}です。", "actual": actual, "exact": good})
    summary[str(noise_count)] = {"exact": exact, "total": len(cases)}
    print("noise", noise_count, exact, "/", len(cases), flush=True)

RESULT.write_text(json.dumps({"checkpoint": str(CHECKPOINT), "summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
