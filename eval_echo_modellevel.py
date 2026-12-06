# model-level echo robustness eval (no server filtering): does an answered-QA echo turn in the
# prompt context break retrieval? compares checkpoints (control vs echo-trained), research-log #96
import json
import os
import random
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/echo_modellevel.json")
VALUE_CHARS = "あいうえおかきけこさしすせただちってでとどなにのはばへべまょよらりをんカゲザスタデハパムメモユラルレンー"


def encode(text, stoi):
    import tokutil
    return tokutil.encode(text, stoi)


@torch.no_grad()
def update(model, text, stoi, state=None):
    ids = encode(text, stoi)
    for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
        x = torch.tensor([ids[start:start + ac.BLOCK_SIZE]], dtype=torch.long)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True)
    return state


def build_model(checkpoint):
    meta = checkpoint["meta"]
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
        token_lengths=[len(itos[i]) for i in range(meta["vocab_size"])], copy_cache=checkpoint.get("copy_cache", False),
        cache_gate=checkpoint.get("cache_gate", False), hidden_key=checkpoint.get("hidden_key", False),
        hidden_key_dim=checkpoint.get("hidden_key_dim"), split_key_score=checkpoint.get("split_key_score", False),
        memory_kind=checkpoint.get("memory_kind", "fast"),
    )
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    return model, meta


# reuse the exact inference path of test_memory_scaling.generate but with a raw prompt string
import test_memory_scaling as tms


def gen_raw(model, stoi, itos, raw_prompt, state):
    # raw_prompt includes full conversation; generate() prepends nothing if we pass after the first prefix
    return tms.generate(model, stoi, itos, raw_prompt, state)


def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    meta = checkpoint["meta"]
    stoi, itos = meta["stoi"], meta["itos"]
    model, _ = build_model(checkpoint)
    chars = [ch for ch in VALUE_CHARS if ch in stoi]
    random.seed(7)
    rows = []

    def fact(kind, value):
        return f"ユーザー: 好きな{kind}は{value}です。\n"

    def case(group, kind_a, val_a, kind_b, val_b):
        # write both facts, then query B under various echo contexts
        def fresh_state():
            state = update(model, fact(kind_a, val_a), stoi)
            return update(model, fact(kind_b, val_b), stoi, state)
        expect = f"{val_b}です。"
        ans_b = f"{val_a}です。"
        base = gen_raw(model, stoi, itos, f"好きな{kind_b}は？", fresh_state())
        # echo: full QA pair of A then query B (prompt injection inside the user-turn wrapping)
        echo_qa = gen_raw(model, stoi, itos, f"好きな{kind_a}は？\n応答: {ans_b}\nユーザー: 好きな{kind_b}は？", fresh_state())
        echo_q = gen_raw(model, stoi, itos, f"好きな{kind_a}は？\nユーザー: 好きな{kind_b}は？", fresh_state())
        echo_same = gen_raw(model, stoi, itos, f"好きな{kind_b}は？\n応答: {expect}\nユーザー: 好きな{kind_b}は？", fresh_state())
        noise = gen_raw(model, stoi, itos, f"こんにちは\n応答: こんにちは。何を手伝いますか。\nユーザー: 好きな{kind_b}は？", fresh_state())
        for name, actual in (("base", base), ("echo_qa", echo_qa), ("echo_query_only", echo_q), ("echo_same", echo_same), ("noise", noise)):
            rows.append({"group": group, "case": name, "expected": expect, "actual": actual, "exact": actual == expect})

    case("kanji", "猫", "夜行性", "犬", "哺乳類")
    for i in range(10):
        ka = "".join(random.choice(chars) for _ in range(3))
        va = "".join(random.choice(chars) for _ in range(3))
        kb = "".join(random.choice(chars) for _ in range(3))
        vb = "".join(random.choice(chars) for _ in range(3))
        case(f"rand{i}", ka, va, kb, vb)

    summary = {}
    for row in rows:
        key = row["case"]
        summary.setdefault(key, {"exact": 0, "total": 0})
        summary[key]["total"] += 1
        summary[key]["exact"] += 1 if row["exact"] else 0
    out = {"checkpoint": str(CHECKPOINT), "summary": summary, "rows": rows[:12]}
    RESULT.parent.mkdir(exist_ok=True)
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
