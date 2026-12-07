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
WRITE_MODE = os.environ.get("WRITE_MODE", "natural")
MAX_COPY_ENTRIES = int(os.environ.get("MAX_COPY_ENTRIES", "0"))
WRITE_THRESHOLD = float(os.environ.get("WRITE_THRESHOLD", "0"))
VALUE_ONLY = os.environ.get("VALUE_ONLY", "0") == "1"
REPLACE_STRENGTH = os.environ.get("REPLACE_STRENGTH", "")


@torch.no_grad()
def update_selective(model, text, stoi, state=None):
    ids = ms.encode(text, stoi)
    prefix_len = len(ms.encode(text[:text.index("応答: ") + len("応答: ")], stoi))
    mask = [False] * len(ids)
    end = len(ids)
    if VALUE_ONLY:
        response = text[text.index("応答: ") + len("応答: "):]
        value = response[:response.index("です。")]
        prefix_value = text[:text.index("応答: ") + len("応答: ")] + value
        end = len(ms.encode(prefix_value, stoi))
    for index in range(max(prefix_len - 1, 0), end):
        mask[index] = True
    # overlap one token because chunk position 0 has no previous-token key to write
    for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
        chunk = ids[start:start + ac.BLOCK_SIZE]
        chunk_mask = mask[start:start + ac.BLOCK_SIZE]
        x = torch.tensor([chunk], dtype=torch.long)
        update_mask = torch.tensor([chunk_mask], dtype=torch.bool)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, update_mask=update_mask)
    return state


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
        hidden_key=checkpoint.get("hidden_key", False), hidden_key_dim=checkpoint.get("hidden_key_dim"), split_key_score=checkpoint.get("split_key_score", False), memory_kind=checkpoint.get("memory_kind", "fast"),
    )
    if os.environ.get("LOGIT_SCALE"):
        import torch as _t
        model.blocks[4].copy_cache_logit_scale.data = _t.log(_t.tensor(float(os.environ["LOGIT_SCALE"])))
    if os.environ.get("HIDDEN_BETA_SCALE") and hasattr(model.blocks[4], "hidden_beta_scale"):
        model.blocks[4].hidden_beta_scale = float(os.environ["HIDDEN_BETA_SCALE"])
    if os.environ.get("CROWD_FACTOR") and hasattr(model.blocks[4], "crowd_beta_factor"):
        model.blocks[4].crowd_beta_factor = float(os.environ["CROWD_FACTOR"])
    if os.environ.get("HIDDEN_KEY_SCALE") and hasattr(model.blocks[4], "hidden_key_scale"):
        model.blocks[4].hidden_key_scale = float(os.environ["HIDDEN_KEY_SCALE"])
    if os.environ.get("SPLIT_KEY_SCORE") and hasattr(model.blocks[4], "split_key_score"):
        model.blocks[4].split_key_score = os.environ.get("SPLIT_KEY_SCORE") == "1"
    if os.environ.get("HIDDEN_SCORE_LOW") and hasattr(model.blocks[4], "hidden_score_low"):
        model.blocks[4].hidden_score_low = float(os.environ["HIDDEN_SCORE_LOW"])
    model.load_state_dict(checkpoint["model_state"])
    if MAX_COPY_ENTRIES and hasattr(model.blocks[4], "max_copy_entries"):
        model.blocks[4].max_copy_entries = MAX_COPY_ENTRIES
    if WRITE_THRESHOLD and hasattr(model.blocks[4], "copy_write_threshold"):
        model.blocks[4].copy_write_threshold = WRITE_THRESHOLD
    if REPLACE_STRENGTH and hasattr(model.blocks[4], "copy_replace_strength"):
        model.blocks[4].copy_replace_strength = float(REPLACE_STRENGTH)
    model.eval()
    random.seed(77)
    chars = [ch for ch in ms.VALUE_CHARS if ch in stoi]
    rows = []
    cache_entries = {}
    for count in [int(x) for x in os.environ.get("COUNTS", "1,5,10,20,40").split(",")]:
        kinds = set()
        while len(kinds) < count:
            kinds.add("".join(random.choice(chars) for _ in range(random.choice([2, 3, 4]))))
        facts = []
        for kind in sorted(kinds):
            value = "".join(random.choice(chars) for _ in range(random.choice([2, 3, 4, 6])))
            facts.append((kind, value))
        state = None
        for kind, value in facts:
            if WRITE_MODE == "canonical":
                text = f"ユーザー: 好きな{kind}は？\n応答: {value}です。◆\n"
            else:
                text = ms.fact(kind, value)
            state = update_selective(model, text, stoi, state) if WRITE_MODE == "canonical" else ms.update(model, text, stoi, state)
        cache_entries[f"facts-{count}"] = int(state[0][1][0].size(1))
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
    result = {"checkpoint": str(CHECKPOINT), "write_mode": WRITE_MODE, "max_copy_entries": MAX_COPY_ENTRIES or None, "cache_entries": cache_entries, "exact": exact, "total": len(rows), "accuracy": exact / len(rows), "groups": groups, "rows": rows}
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"exact": exact, "total": len(rows), "groups": groups}, ensure_ascii=False))


if __name__ == "__main__":
    main()
