import json
import os
import random
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy256_mem64_splitkey_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/passage_qa_splitkey.json")
COUNT = int(os.environ.get("COUNT", "10"))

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


def write_variants(kind, value):
    return {
        "canonical": f"ユーザー: 好きな{kind}は？\n応答: {value}です。◆\n",
        "natural": f"ユーザー: 好きな{kind}は{value}です。\n",
        "ga_variant": f"ユーザー: {kind}は{value}が好きです。\n",
        "watashi_variant": f"ユーザー: 私の好きな{kind}は{value}です。\n",
    }


def query_variants(kind):
    return {
        "trained": f"好きな{kind}は？",
        "nani_variant": f"{kind}は何が好きですか？",
        "oshiete_variant": f"好きな{kind}を教えて",
    }


random.seed(31)
chars = [ch for ch in ms.VALUE_CHARS if ch in stoi]
facts = []
for _ in range(COUNT):
    kind = "".join(random.choice(chars) for _ in range(3))
    value = "".join(random.choice(chars) for _ in range(3))
    facts.append((kind, value))

rows = []
summary = {}
for wname in write_variants("", ""):
    for qname in query_variants(""):
        key = f"{wname}/{qname}"
        exact = 0
        for kind, value in facts:
            state = ms.update(model, write_variants(kind, value)[wname], stoi, None)
            actual = ms.generate(model, stoi, itos, query_variants(kind)[qname], state)
            good = value in actual
            exact += good
            rows.append({"write": wname, "query": qname, "expected": value, "actual": actual, "contained": good})
        summary[key] = {"exact": exact, "total": len(facts)}
        print(key, exact, "/", len(facts), flush=True)

# control a: parametric only, no memory write
exact = 0
for kind, value in facts:
    actual = ms.generate(model, stoi, itos, query_variants(kind)["trained"], None)
    exact += value in actual
summary["control_no_memory/trained"] = {"exact": exact, "total": len(facts)}
print("control_no_memory", exact, "/", len(facts), flush=True)

# control c: in-context fact inside prompt, memory write disabled
exact = 0
for kind, value in facts:
    prompt = f"好きな{kind}は{value}です。では、好きな{kind}は？"
    actual = ms.generate(model, stoi, itos, prompt, None)
    exact += value in actual
summary["in_context/trained"] = {"exact": exact, "total": len(facts)}
print("in_context", exact, "/", len(facts), flush=True)

RESULT.write_text(json.dumps({"checkpoint": str(CHECKPOINT), "count": COUNT, "summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
