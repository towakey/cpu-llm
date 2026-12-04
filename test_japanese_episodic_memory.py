import json
import os
import pickle
import random
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_episodic_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/japanese_episodic_memory_test.json")
QUERY_UPDATE_ENV = os.environ.get("QUERY_UPDATE")
QUERY_UPDATE = QUERY_UPDATE_ENV == "1" if QUERY_UPDATE_ENV is not None else True
FOODS = ["寿司", "ラーメン", "カレー", "りんご", "味噌汁", "うどん", "パン"]
COLORS = ["青", "赤", "白", "黒", "緑", "黄色"]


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


def fact_text(kind, value):
    return f"ユーザー: 好きな{kind}は{value}です。\n"


@torch.no_grad()
def update_memory(model, text, stoi, state=None):
    ids = encode(text, stoi)
    x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
    _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True)
    return state


@torch.no_grad()
def generate(model, stoi, itos, prompt, state=None):
    ids = encode("ユーザー: " + prompt + "\n応答: ", stoi)
    output = []
    for _ in range(40):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, memory_state=state, update_memory=QUERY_UPDATE)
        next_id = int(torch.argmax(logits[0, -1]))
        if next_id == stoi["◆"]:
            break
        output.append(next_id)
        ids.append(next_id)
    return "".join(itos[i] for i in output).strip()


def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    global QUERY_UPDATE
    if QUERY_UPDATE_ENV is None:
        QUERY_UPDATE = checkpoint.get("query_update", True)
    meta = checkpoint["meta"]
    stoi = meta["stoi"]
    itos = meta["itos"]
    model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"],
        memory_dim=checkpoint.get("memory_dim", 32),
        alpha_scale=checkpoint.get("alpha_scale", 0.001),
        theta_scale=checkpoint.get("theta_scale", 0.2),
        adaptive=checkpoint.get("adaptive", True),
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
    if os.environ.get("REPLACE_STRENGTH") and hasattr(model.blocks[4], "copy_replace_strength"):
        model.blocks[4].copy_replace_strength = float(os.environ["REPLACE_STRENGTH"])
    model.load_state_dict(checkpoint["model_state"])
    model.eval()

    rows = []

    def add(name, expected, actual):
        rows.append({"case": name, "expected": expected, "actual": actual, "exact": expected == actual})

    for value in FOODS:
        state = update_memory(model, fact_text("食べ物", value), stoi)
        add(f"single-food-{value}", f"{value}です。", generate(model, stoi, itos, "好きな食べ物は？", state))
    for value in COLORS:
        state = update_memory(model, fact_text("色", value), stoi)
        add(f"single-color-{value}", f"{value}です。", generate(model, stoi, itos, "好きな色は？", state))

    for kind, value in [("食べ物", "すし"), ("食べ物", "カメ"), ("色", "あお"), ("色", "あか")]:
        state = update_memory(model, fact_text(kind, value), stoi)
        add(f"novel-{kind}-{value}", f"{value}です。", generate(model, stoi, itos, f"好きな{kind}は？", state))

    value_chars = [ch for ch in "あいうえおかがきけこごさざしすせただちってでとどなにのはばへべまょよらりをんカゲザスタデハパムメモユラルレンー" if ch in stoi]
    random.seed(9)
    for index in range(20):
        kind = "食べ物" if index % 2 == 0 else "色"
        value = "".join(random.choice(value_chars) for _ in range(random.choice([1, 2, 3])))
        state = update_memory(model, fact_text(kind, value), stoi)
        add(f"random-novel-{index}", f"{value}です。", generate(model, stoi, itos, f"好きな{kind}は？", state))

    for food, color in [("寿司", "青"), ("ラーメン", "赤"), ("味噌汁", "黄色")]:
        state = update_memory(model, fact_text("食べ物", food), stoi)
        state = update_memory(model, fact_text("色", color), stoi, state)
        add(f"two-food-{food}", f"{food}です。", generate(model, stoi, itos, "好きな食べ物は？", state))
        add(f"two-color-{color}", f"{color}です。", generate(model, stoi, itos, "好きな色は？", state))

    for old, new in [("寿司", "カレー"), ("ラーメン", "うどん")]:
        state = update_memory(model, fact_text("食べ物", old), stoi)
        state = update_memory(model, fact_text("食べ物", new), stoi, state)
        add(f"rewrite-{old}-{new}", f"{new}です。", generate(model, stoi, itos, "好きな食べ物は？", state))

    for value in ["寿司", "ラーメン"]:
        state = update_memory(model, fact_text("食べ物", value), stoi)
        for prompt, answer in [("こんにちは", "こんにちは。何を手伝いますか。"), ("おはよう", "おはようございます。")]:
            state = update_memory(model, f"ユーザー: {prompt}\n応答: {answer}◆", stoi, state)
        add(f"noise-{value}", f"{value}です。", generate(model, stoi, itos, "好きな食べ物は？", state))

    exact = sum(row["exact"] for row in rows)
    result = {"checkpoint": str(CHECKPOINT), "exact": exact, "total": len(rows), "accuracy": exact / len(rows), "rows": rows}
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
