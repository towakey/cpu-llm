import json
import os
import random
import sys
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms
import test_memory_manyfacts as mf

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy256_mem64_splitkey_seed1337.pt")
COUNT = int(os.environ.get("COUNT", "100"))
RESULT = ROOT / os.environ.get("RESULT", "results/probe_beta_scale.json")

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
model.eval()
block = model.blocks[4]
block.crowd_beta = False

random.seed(77)
chars = [ch for ch in ms.VALUE_CHARS if ch in stoi]
kinds = set()
while len(kinds) < COUNT:
    kinds.add("".join(random.choice(chars) for _ in range(random.choice([2, 3, 4]))))
facts = []
for kind in sorted(kinds):
    value = "".join(random.choice(chars) for _ in range(random.choice([2, 3, 4, 6])))
    facts.append((kind, value))

state = None
for kind, value in facts:
    text = f"ユーザー: 好きな{kind}は？\n応答: {value}です。◆\n"
    state = mf.update_selective(model, text, stoi, state)

# snapshot state tensors once, restore per scale (state mutated only during writes, generation is read-only)
results = {}
for scale in [float(x) for x in os.environ.get("SCALES", "0,0.5,1,2,4").split(",")]:
    block.hidden_beta_scale = scale
    exact = 0
    rows = []
    for index, (kind, value) in enumerate(facts):
        actual = ms.generate(model, stoi, itos, f"好きな{kind}は？", state)
        expected = f"{value}です。"
        good = expected == actual
        exact += good
        rows.append({"case": index, "exact": good})
    results[str(scale)] = {"exact": exact, "total": len(facts)}
    print(scale, exact, "/", len(facts))
    sys.stdout.flush()
RESULT.write_text(json.dumps({"checkpoint": str(CHECKPOINT), "count": COUNT, "scales": results}, ensure_ascii=False, indent=2), encoding="utf-8")
