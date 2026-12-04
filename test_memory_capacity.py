import json
import os
import random
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_attmem64_gate_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/memory_capacity_attmem64_gate.json")

KINDS = ["食べ物", "色", "動物", "趣味", "映画", "音楽", "本"]
NORMAL = [
    ("こんにちは", "こんにちは。何を手伝いますか。"),
    ("おはよう", "おはようございます。"),
    ("名前は", "私は小さな日本語モデルです。"),
    ("今日の天気は", "天気の情報はまだ持っていません。"),
]
VALUE_CHARS = "あいうえおかがきけこごさざしすせただちってでとどなにのはばへべまょよらりをんカゲザスタデハパムメモユラルレンー"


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
        ngram_key=checkpoint.get("ngram_key", False),
        trigram_key=checkpoint.get("trigram_key", False),
        token_value=checkpoint.get("token_value", False),
        sparse_key=checkpoint.get("sparse_key", False),
        random_key_dim=checkpoint.get("random_key_dim", 0),
        multiscale_key=checkpoint.get("multiscale_key", False),
        sparse_order=checkpoint.get("sparse_order", 2),
        hybrid_key=checkpoint.get("hybrid_key", False),
        repeat_key=checkpoint.get("repeat_key", False),
        copy_dim=checkpoint.get("copy_dim"), context_key=checkpoint.get("context_key", False), length_key=checkpoint.get("length_key", False), token_lengths=[len(itos[i]) for i in range(meta["vocab_size"])], copy_cache=checkpoint.get("copy_cache", False), cache_gate=checkpoint.get("cache_gate", False), hidden_key=checkpoint.get("hidden_key", False), hidden_key_dim=checkpoint.get("hidden_key_dim"), split_key_score=checkpoint.get("split_key_score", False), memory_kind=checkpoint.get("memory_kind", "fast"),
    )
    if os.environ.get("REPLACE_STRENGTH") and hasattr(model.blocks[4], "copy_replace_strength"):
        model.blocks[4].copy_replace_strength = float(os.environ["REPLACE_STRENGTH"])
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    random.seed(41)
    chars = [ch for ch in ms.VALUE_CHARS if ch in stoi]
    values = {}
    for kind in KINDS:
        values[kind] = "".join(random.choice(chars) for _ in range(3))
    rows = []

    def add(group, case, expected, actual):
        rows.append({"group": group, "case": case, "expected": expected, "actual": actual, "exact": expected == actual})

    final_state = None
    for count in [1, 3, 5, 7]:
        state = None
        for kind in KINDS[:count]:
            state = ms.update(model, ms.fact(kind, values[kind]), stoi, state)
        if count == 7:
            final_state = state
        for kind in KINDS[:count]:
            actual = ms.generate(model, stoi, itos, f"好きな{kind}は？", state)
            add(f"capacity-{count}", kind, f"{values[kind]}です。", actual)

    for prompt, expected in NORMAL:
        actual = ms.generate(model, stoi, itos, prompt, final_state)
        add("normal-after-7", prompt, expected, actual)

    value = "".join(random.choice(chars) for _ in range(8))
    state = ms.update(model, ms.fact("食べ物", value), stoi)
    actual = ms.generate(model, stoi, itos, "好きな食べ物は？", state)
    add("long-after-capacity", "len8", f"{value}です。", actual)

    groups = {}
    for row in rows:
        group = groups.setdefault(row["group"], {"exact": 0, "total": 0})
        group["total"] += 1
        group["exact"] += row["exact"]
    exact = sum(row["exact"] for row in rows)
    result = {"checkpoint": str(CHECKPOINT), "exact": exact, "total": len(rows), "accuracy": exact / len(rows), "groups": groups, "values": values, "rows": rows}
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"exact": exact, "total": len(rows), "groups": groups}, ensure_ascii=False))


if __name__ == "__main__":
    main()
