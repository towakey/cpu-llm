import json
import os
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_tiny_adaptive_v2_seed1337.pt")
RESULT_PATH = ROOT / os.environ.get("RESULT", "results/japanese_response_test.json")
QUERY_UPDATE_ENV = os.environ.get("QUERY_UPDATE")
QUERY_UPDATE = QUERY_UPDATE_ENV == "1" if QUERY_UPDATE_ENV is not None else True

CASES = [
    ("こんにちは", "こんにちは。何を手伝いますか。"),
    ("おはよう", "おはようございます。"),
    ("名前は", "私は小さな日本語モデルです。"),
    ("日本語で答えて", "はい。日本語で答えます。"),
    ("今日の天気は", "天気の情報はまだ持っていません。"),
]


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
def generate(model, stoi, itos, prompt, max_chars=80):
    ids = encode("ユーザー: " + prompt + "\n応答: ", stoi)
    state = None
    output = []
    eos_id = stoi.get("◆")
    for _ in range(max_chars):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, memory_state=state, update_memory=QUERY_UPDATE)
        next_id = int(torch.argmax(logits[0, -1]))
        if next_id == eos_id:
            break
        output.append(next_id)
        ids.append(next_id)
    return "".join(itos[i] for i in output).strip()


@torch.no_grad()
def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    global QUERY_UPDATE
    if QUERY_UPDATE_ENV is None:
        QUERY_UPDATE = checkpoint.get("query_update", True)
    meta = checkpoint["meta"]
    itos = meta["itos"]
    model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"],
        memory_dim=checkpoint.get("memory_dim", 32),
        alpha_scale=checkpoint.get("alpha_scale", 0.001),
        theta_scale=checkpoint.get("theta_scale", 0.1),
        adaptive=checkpoint.get("adaptive", False),
        token_key=checkpoint.get("token_key", False),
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
    model.load_state_dict(checkpoint["model_state"], strict=False)
    model.eval()
    rows = []
    for prompt, expected in CASES:
        actual = generate(model, meta["stoi"], meta["itos"], prompt)
        rows.append({
            "prompt": prompt,
            "expected": expected,
            "actual": actual,
            "exact": actual == expected,
            "prefix": actual.startswith(expected[:4]),
        })
    result = {
        "checkpoint": str(CHECKPOINT),
        "rows": rows,
        "exact": sum(row["exact"] for row in rows),
        "prefix": sum(row["prefix"] for row in rows),
    }
    RESULT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
