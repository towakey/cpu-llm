import json
import os
import random
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_tokenkey2_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/memory_scaling_tokenkey2.json")
QUERY_UPDATE_ENV = os.environ.get("QUERY_UPDATE")
QUERY_UPDATE = QUERY_UPDATE_ENV == "1" if QUERY_UPDATE_ENV is not None else True
VALUE_CHARS = "あいうえおかがきけこごさざしすせただちってでとどなにのはばへべまょよらりをんカゲザスタデハパムメモユラルレンー"


def encode(text, stoi):
    import tokutil
    return tokutil.encode(text, stoi)


@torch.no_grad()
def update(model, text, stoi, state=None):
    ids = encode(text, stoi)
    # overlap one token because chunk position 0 has no previous-token key to write
    for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
        x = torch.tensor([ids[start:start + ac.BLOCK_SIZE]], dtype=torch.long)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, semantic_update=os.environ.get("TEST_SEMANTIC_UPDATE", "1") != "0", write_only=True)
    return state


@torch.no_grad()
def generate(model, stoi, itos, prompt, state, max_tokens=60):
    ids = encode("ユーザー: " + prompt + "\n応答: ", stoi)
    episode_boost = float(os.environ.get("COPY_EPISODE_PROMPT_BOOST", "0"))
    exact_match = None
    episode_result = ac.prompt_episode_bias(state, ids, stoi.get("◆"), episode_boost, return_match=True)
    if episode_result is not None:
        episode_bias, exact_match = episode_result
    else:
        episode_bias = None
    span_match = None
    if episode_bias is None:
        span_result = ac.prompt_span_episode_bias(state, ids, stoi.get("◆"), episode_boost, stoi.get("は？\n応答: "), return_match=True)
        if span_result is not None:
            episode_bias, span_match = span_result
            boundary_ids = {stoi[x] for x in ("は", "と", "に", "は？\n応答: ", "？\n応答: ", "\n応答: ") if x in stoi}
            if not ac.span_match_is_complete(ids, span_match, boundary_ids):
                episode_bias = None
                span_match = None
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.copy_episode_bias = episode_bias
            block.copy_direct_byte_token_ids = ac.byte_token_ids(itos)
        if hasattr(block, "chain_prev_batched"):
            block.chain_prev_batched = None
    exact_lock = exact_match is not None and os.environ.get("COPY_EPISODE_EXACT_LOCK", "1") != "0"
    if exact_lock:
        for block in model.blocks:
            if hasattr(block, "chain_prev_batched"):
                block.chain_prev_batched = exact_match["answer_start"]
    elif span_match and span_match["matches"] == 1 and os.environ.get("COPY_EPISODE_SPAN_LOCK", "1") != "0":
        for block in model.blocks:
            if hasattr(block, "chain_prev_batched"):
                block.chain_prev_batched = span_match["answer_start"]
    output = []
    debug = os.environ.get("DEBUG_GENERATE") == "1"
    if debug:
        print("debug_span", span_match, "query_update", QUERY_UPDATE)
    chain_block = next((b for b in model.blocks if hasattr(b, "direct_chain_token")), None)
    if not QUERY_UPDATE and chain_block is not None and state is not None and hasattr(chain_block, "direct_chain_episode"):
        direct_episode = chain_block.direct_chain_episode(state[0][1], max_tokens, stoi.get("◆", -1))
        if direct_episode is not None:
            direct_ids, _hit_eos = direct_episode
            output.extend(direct_ids)
            ids.extend(direct_ids)
            import tokutil
            return tokutil.decode(output, itos).strip()
    for step in range(max_tokens):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        direct_id = None
        if not QUERY_UPDATE and chain_block is not None and state is not None:
            direct_id = chain_block.direct_chain_token(state[0][1])
        if debug and step == 0:
            block = next((b for b in model.blocks if hasattr(b, "chain_prev_batched")), None)
            mem_c = state[0][1]
            valid = mem_c[2]
            print("debug_before", "chain", getattr(block, "chain_prev_batched", None), "valid5", bool(valid[0, 5]), "bias5", float(block.copy_episode_bias[5]), "id5", int(mem_c[3][0, 5]))
        if direct_id is None:
            logits = model(x, memory_state=state, update_memory=QUERY_UPDATE, last_only=not QUERY_UPDATE)
            next_id = int(torch.argmax(logits[0, -1]))
        else:
            next_id = direct_id
        if debug and step < 3:
            block = next((b for b in model.blocks if hasattr(b, "chain_prev_batched")), None)
            print("debug_step", step, next_id, itos[next_id], "chain", getattr(block, "chain_prev_batched", None), "direct", getattr(block, "copy_direct_last", None))
        if next_id == stoi["◆"]:
            break
        output.append(next_id)
        ids.append(next_id)
    import tokutil
    return tokutil.decode(output, itos).strip()


def fact(kind, value):
    return f"ユーザー: 好きな{kind}は{value}です。\n"


def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    global QUERY_UPDATE
    if QUERY_UPDATE_ENV is None:
        QUERY_UPDATE = checkpoint.get("query_update", True)
    # width auto-detect mirrors memory_server: scaled checkpoints otherwise crash the
    # constructor with shape mismatches (width256 stores no explicit hyperparameter)
    _tok_weight = checkpoint.get("model_state", {}).get("tok_emb.weight")
    if _tok_weight is not None and "N_EMBD" not in os.environ and _tok_weight.shape[1] != ac.N_EMBD:
        ac.N_EMBD = int(_tok_weight.shape[1])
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
    if os.environ.get("HIDDEN_KEY_SCALE") and hasattr(model.blocks[4], "hidden_key_scale"):
        model.blocks[4].hidden_key_scale = float(os.environ["HIDDEN_KEY_SCALE"])
    if os.environ.get("SPLIT_KEY_SCORE") and hasattr(model.blocks[4], "split_key_score"):
        model.blocks[4].split_key_score = os.environ.get("SPLIT_KEY_SCORE") == "1"
    if os.environ.get("HIDDEN_SCORE_LOW") and hasattr(model.blocks[4], "hidden_score_low"):
        model.blocks[4].hidden_score_low = float(os.environ["HIDDEN_SCORE_LOW"])
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    chars = [ch for ch in VALUE_CHARS if ch in stoi]
    random.seed(21)
    rows = []

    def add(group, name, expected, actual):
        rows.append({"group": group, "case": name, "expected": expected, "actual": actual, "exact": expected == actual})

    for length in [1, 2, 3, 4, 6, 8]:
        for index in range(5):
            value = "".join(random.choice(chars) for _ in range(length))
            state = update(model, fact("食べ物", value), stoi)
            actual = generate(model, stoi, itos, "好きな食べ物は？", state)
            add(f"length-{length}", f"len{length}-{index}", f"{value}です。", actual)

    schema_cases = [("動物", "カメ"), ("動物", "すし"), ("趣味", "メモ"), ("趣味", "あお")]
    for kind, value in schema_cases:
        state = update(model, fact(kind, value), stoi)
        actual = generate(model, stoi, itos, f"好きな{kind}は？", state)
        add("schema", f"{kind}-{value}", f"{value}です。", actual)

    multi_values = [("食べ物", "すし"), ("色", "あお"), ("動物", "カメ"), ("趣味", "メモ")]
    for count in [1, 2, 3, 4]:
        state = None
        for kind, value in multi_values[:count]:
            state = update(model, fact(kind, value), stoi, state)
        for kind, value in multi_values[:count]:
            actual = generate(model, stoi, itos, f"好きな{kind}は？", state)
            add("multi", f"multi{count}-{kind}", f"{value}です。", actual)

    noise_dialogues = [
        ("こんにちは", "こんにちは。何を手伝いますか。"),
        ("おはよう", "おはようございます。"),
        ("名前は", "私は小さな日本語モデルです。"),
    ]
    for noise_count in [0, 1, 2, 4, 8]:
        value = "すし"
        state = update(model, fact("食べ物", value), stoi)
        for index in range(noise_count):
            prompt, answer = noise_dialogues[index % len(noise_dialogues)]
            state = update(model, f"ユーザー: {prompt}\n", stoi, state)
        actual = generate(model, stoi, itos, "好きな食べ物は？", state)
        add("noise", f"noise-{noise_count}", f"{value}です。", actual)

    groups = {}
    for row in rows:
        group = groups.setdefault(row["group"], {"exact": 0, "total": 0})
        group["total"] += 1
        group["exact"] += row["exact"]
    exact = sum(row["exact"] for row in rows)
    result = {"checkpoint": str(CHECKPOINT), "query_update": QUERY_UPDATE, "exact": exact, "total": len(rows), "accuracy": exact / len(rows), "groups": groups, "rows": rows}
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"exact": exact, "total": len(rows), "groups": groups}, ensure_ascii=False))


if __name__ == "__main__":
    main()
