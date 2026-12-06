import json
import os
from pathlib import Path

import torch

import arch_compare as ac
from test_memory_scaling import update, fact

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_attmem64_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/memory_interference_attmem64.json")


def encode(text, stoi):
    ids = []
    pos = 0
    max_len = max((len(token) for token in stoi), default=1)
    while pos < len(text):
        for size in range(min(max_len, len(text) - pos), 0, -1):
            piece = text[pos:pos + size]
            if piece in stoi:
                ids.append(stoi[piece])
                pos += size
                break
        else:
            ids.append(stoi.get(chr(10), 0))
            pos += 1
    return ids


@torch.no_grad()
def generate(model, stoi, itos, prompt, state, query_update):
    ids = encode("ユーザー: " + prompt + "\n応答: ", stoi)
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.copy_direct_byte_token_ids = ac.byte_token_ids(itos)
        if hasattr(block, "chain_prev_batched"):
            block.chain_prev_batched = None
    output = []
    for _ in range(60):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, memory_state=state, update_memory=query_update)
        next_id = int(torch.argmax(logits[0, -1]))
        if next_id == stoi["◆"]:
            break
        output.append(next_id)
        ids.append(next_id)
    return "".join(itos[i] for i in output).strip()

FIXED = [
    ("こんにちは", "こんにちは。何を手伝いますか。"),
    ("おはよう", "おはようございます。"),
    ("名前は", "私は小さな日本語モデルです。"),
    ("日本語で答えて", "はい。日本語で答えます。"),
    ("今日の天気は", "天気の情報はまだ持っていません。"),
]
FACTS = [("食べ物", "すし"), ("色", "あお"), ("動物", "カメ"), ("趣味", "メモ")]
ACK = [
    ("好きな映画はユメです。", "はい。"),
    ("好きな音楽はラレです。", "はい。"),
]


@torch.no_grad()
def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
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
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    query_update = checkpoint.get("query_update", True)
    rows = []
    for count in [1, 2, 3, 4]:
        state = None
        for kind, value in FACTS[:count]:
            state = update(model, fact(kind, value), stoi, state)
        for prompt, expected in FIXED:
            actual = generate(model, stoi, itos, prompt, state, query_update)
            rows.append({"group": f"normal-{count}", "case": prompt, "expected": expected, "actual": actual, "exact": actual == expected})
        for prompt, expected in ACK:
            actual = generate(model, stoi, itos, prompt, state, query_update)
            rows.append({"group": f"ack-{count}", "case": prompt, "expected": expected, "actual": actual, "exact": actual == expected})
        for kind, value in FACTS[:count]:
            expected = f"{value}です。"
            actual = generate(model, stoi, itos, f"好きな{kind}は？", state, query_update)
            rows.append({"group": f"memory-{count}", "case": kind, "expected": expected, "actual": actual, "exact": actual == expected})
    groups = {}
    for row in rows:
        group = groups.setdefault(row["group"], {"exact": 0, "total": 0})
        group["exact"] += row["exact"]
        group["total"] += 1
    normal_exact = sum(row["exact"] for row in rows if row["group"].startswith("normal"))
    normal_total = sum(row["total"] for key, row in groups.items() if key.startswith("normal"))
    ack_exact = sum(row["exact"] for row in rows if row["group"].startswith("ack"))
    ack_total = sum(row["total"] for key, row in groups.items() if key.startswith("ack"))
    memory_exact = sum(row["exact"] for row in rows if row["group"].startswith("memory"))
    memory_total = sum(row["total"] for key, row in groups.items() if key.startswith("memory"))
    result = {"checkpoint": str(CHECKPOINT), "normal_exact": normal_exact, "normal_total": normal_total, "ack_exact": ack_exact, "ack_total": ack_total, "memory_exact": memory_exact, "memory_total": memory_total, "groups": groups, "rows": rows}
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["normal_exact", "normal_total", "ack_exact", "ack_total", "memory_exact", "memory_total"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
