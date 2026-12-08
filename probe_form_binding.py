# controlled form-binding probe: measure first-read copy weights while holding written episodes fixed
import json
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/form_binding_probe.json")

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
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

TRIALS = [
    (("食べ物", "すし"), ("動物", "猫")),
    (("色", "あお"), ("趣味", "メモ")),
    (("野菜", "トマト"), ("果物", "りんご")),
    (("飲み物", "お茶"), ("乗り物", "車")),
    (("国", "日本"), ("都市", "東京")),
    (("作家", "夏目"), ("歌手", "ミク")),
    (("科目", "数学"), ("スポーツ", "サッカー")),
    (("季節", "冬"),("時間", "夜")),
]
FORMS = {
    "exact_full": "ユーザー: 好きな{topic}は？\n応答: ",
    "no_user_prefix": "好きな{topic}は？\n応答: ",
    "no_response_suffix": "ユーザー: 好きな{topic}は？",
    "bare_question": "好きな{topic}は？",
    "wrong_schema": "ユーザー: {topic}とは？\n応答: ",
    "trained_nanika": "ユーザー: {topic}は何が好きですか？\n応答: ",
    "trained_oshiete": "ユーザー: 好きな{topic}を教えて\n応答: ",
}


def canonical_fact(kind, value):
    return f"ユーザー: 好きな{kind}は？\n応答: {value}です。◆\n"


def update_force(model, text, stoi, state=None):
    ids = ms.encode(text, stoi)
    for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
        x = torch.tensor([ids[start:start + ac.BLOCK_SIZE]], dtype=torch.long)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, copy_write_force=True)
    return state


def answer_entry_index(text, stoi, itos):
    ids = ms.encode(text, stoi)
    answer_start = text.index("応答: ") + len("応答: ")
    pos = 0
    for index, token_id in enumerate(ids):
        piece = itos[token_id]
        if pos >= answer_start:
            return index - 1
        pos += len(piece)
    raise ValueError("answer start not aligned")


def entry_count(state):
    return int(state[0][1][0].size(1))


@torch.no_grad()
def probe_prompt(text, state, first_end, second_end, answer_start_entry):
    ids = ms.encode(text, stoi)
    for target in model.blocks:
        if hasattr(target, "copy_chain_boost"):
            target.copy_episode_bias = None
            target.copy_require_episode_match = False
            target.chain_prev_batched = None
            target.copy_debug = []
    x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
    logits = model(x, memory_state=state, update_memory=False, last_only=True)
    _, scores, weights = block.copy_debug[-1]
    entry_weights = weights[1:]
    top_weight, top_index = entry_weights.max(dim=0)
    parts = getattr(block, "copy_score_parts_last", None)
    return {
        "weights": weights,
        "correct_mass": float(weights[1:1 + first_end].sum().item()),
        "answer_start_weight": float(weights[1 + answer_start_entry].item()),
        "answer_start_top": int(top_index.item()) == answer_start_entry,
        "wrong_mass": float(weights[1 + first_end:1 + second_end].sum().item()),
        "null_weight": float(weights[0].item()),
        "top_weight": float(top_weight.item()),
        "top_entry": int(top_index.item()),
        "top_correct": int(top_index.item()) < first_end,
        "hidden_score": round(parts[0], 4) if parts else None,
        "sparse_score": round(parts[1], 4) if parts else None,
        "next_token": itos[int(torch.argmax(logits[0, -1]).item())],
    }


rows = []
for trial_index, ((kind, value), (other_kind, other_value)) in enumerate(TRIALS):
    state = None
    first_text = canonical_fact(kind, value)
    answer_start_entry = answer_entry_index(first_text, stoi, itos)
    state = update_force(model, first_text, stoi, state)
    first_end = entry_count(state)
    state = update_force(model, canonical_fact(other_kind, other_value), stoi, state)
    second_end = entry_count(state)
    for form, template in FORMS.items():
        metrics = probe_prompt(template.format(topic=kind), state, first_end, second_end, answer_start_entry)
        rows.append({
            "trial": trial_index,
            "kind": kind,
            "other_kind": other_kind,
            "form": form,
            "first_entries": first_end,
            "answer_start_entry": answer_start_entry,
            "second_entries": second_end - first_end,
            **{key: val for key, val in metrics.items() if key != "weights"},
        })

summary = {}
for form in FORMS:
    form_rows = [row for row in rows if row["form"] == form]
    summary[form] = {
        "correct_mass": round(sum(row["correct_mass"] for row in form_rows) / len(form_rows), 4),
        "wrong_mass": round(sum(row["wrong_mass"] for row in form_rows) / len(form_rows), 4),
        "null_weight": round(sum(row["null_weight"] for row in form_rows) / len(form_rows), 4),
        "answer_start_weight": round(sum(row["answer_start_weight"] for row in form_rows) / len(form_rows), 4),
        "answer_start_top": sum(1 for row in form_rows if row["answer_start_top"]),
        "top_correct": sum(1 for row in form_rows if row["top_correct"]),
        "total": len(form_rows),
    }
result = {"checkpoint": str(CHECKPOINT), "summary": summary, "rows": rows}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
