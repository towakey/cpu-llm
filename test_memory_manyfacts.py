import json
import os
import random
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy256_mem64_copycachegate2_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/memory_manyfacts_greedy256_copycachegate2.json")


def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    ms.QUERY_UPDATE = checkpoint.get("query_update", True)
    meta = checkpoint["meta"]
    stoi = meta["stoi"]
    itos = meta["itos"]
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
        memory_kind=checkpoint.get("memory_kind", "fast"),
    )
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    random.seed(77)
    chars = [ch for ch in ms.VALUE_CHARS if ch in stoi]
    rows = []
    for count in [1, 5, 10, 20, 40]:
        kinds = set()
        while len(kinds) < count:
            kinds.add("".join(random.choice(chars) for _ in range(random.choice([2, 3, 4]))))
        facts = []
        for kind in sorted(kinds):
            value = "".join(random.choice(chars) for _ in range(random.choice([2, 3, 4, 6])))
            facts.append((kind, value))
        state = None
        for kind, value in facts:
            state = ms.update(model, ms.fact(kind, value), stoi, state)
        for index, (kind, value) in enumerate(facts):
            actual = ms.generate(model, stoi, itos, f"好きな{kind}は？", state)
            expected = f"{value}です。"
            rows.append({"group": f"facts-{count}", "case": f"{count}-{index}", "kind": kind, "expected": expected, "actual": actual, "exact": expected == actual})
    groups = {}
    for row in rows:
        group = groups.setdefault(row["group"], {"exact": 0, "total": 0})
        group["total"] += 1
        group["exact"] += row["exact"]
    exact = sum(row["exact"] for row in rows)
    result = {"checkpoint": str(CHECKPOINT), "exact": exact, "total": len(rows), "accuracy": exact / len(rows), "groups": groups, "rows": rows}
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"exact": exact, "total": len(rows), "groups": groups}, ensure_ascii=False))


if __name__ == "__main__":
    main()
