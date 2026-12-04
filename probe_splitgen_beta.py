import json
import os
import random
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms
import test_memory_manyfacts as mf

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy256_mem64_varietylong_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/probe_splitgen_beta.json")
FIRST_BETA = float(os.environ.get("FIRST_BETA", "8"))
CONT_BETA = float(os.environ.get("CONT_BETA", "2"))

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
block = model.blocks[4]


@torch.no_grad()
def generate_splitbeta(prompt, state):
    ids = ms.encode("ユーザー: " + prompt + "\n応答: ", stoi)
    output = []
    for step in range(60):
        block.hidden_beta_scale = FIRST_BETA if step == 0 else CONT_BETA
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, memory_state=state, update_memory=False)
        next_id = int(torch.argmax(logits[0, -1]))
        if next_id == stoi["◆"]:
            break
        output.append(next_id)
        ids.append(next_id)
    return "".join(itos[i] for i in output).strip()


random.seed(77)
chars = [ch for ch in ms.VALUE_CHARS if ch in stoi]
count = int(os.environ.get("COUNT", "100"))
kinds = set()
while len(kinds) < count:
    kinds.add("".join(random.choice(chars) for _ in range(random.choice([2, 3, 4]))))
facts = []
for kind in sorted(kinds):
    value = "".join(random.choice(chars) for _ in range(random.choice([2, 3, 4, 6])))
    facts.append((kind, value))
state = None
for kind, value in facts:
    text = f"ユーザー: 好きな{kind}は？\n応答: {value}です。◆\n"
    state = mf.update_selective(model, text, stoi, state)
exact = 0
for kind, value in facts:
    actual = generate_splitbeta(f"好きな{kind}は？", state)
    exact += actual == f"{value}です。"
print("canonical", count, exact, "/", len(facts), "first_beta", FIRST_BETA, "cont_beta", CONT_BETA)
RESULT.write_text(json.dumps({"checkpoint": str(CHECKPOINT), "first_beta": FIRST_BETA, "cont_beta": CONT_BETA, "canonical": {"exact": exact, "total": len(facts)}}, ensure_ascii=False, indent=2), encoding="utf-8")
