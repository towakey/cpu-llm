# paired semantic-write role probe: same copy cache, different semantic memory state
import json
import os
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_bs32_doc_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/semantic_write_role_probe.json")

# paired probe must construct the model with semantic writes available; evalenv defaults to inference-off
os.environ["SEMANTIC_WRITE"] = "1"
checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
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

TRIALS = [
    ("食べ物", "すし", "動物", "猫"),
    ("色", "あお", "趣味", "メモ"),
    ("野菜", "トマト", "果物", "りんご"),
    ("飲み物", "お茶", "乗り物", "車"),
]
FORMS = {
    "exact_full": "ユーザー: 好きな{topic}は？\n応答: ",
    "no_user_prefix": "好きな{topic}は？\n応答: ",
    "bare_question": "好きな{topic}は？",
    "wrong_schema": "ユーザー: {topic}とは？\n応答: ",
}


def canonical(kind, value):
    return f"ユーザー: 好きな{kind}は？\n応答: {value}です。◆\n"


def write(text, state, semantic_update):
    ids = ms.encode(text, stoi)
    for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
        x = torch.tensor([ids[start:start + ac.BLOCK_SIZE]], dtype=torch.long)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, semantic_update=semantic_update, copy_write_force=True, write_only=True)
    return state


@torch.no_grad()
def probe(prompt, state, target):
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.copy_episode_bias = None
            block.copy_require_episode_match = False
            block.chain_prev_batched = None
    ids = ms.encode(prompt, stoi)
    x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
    logits = model(x, memory_state=state, update_memory=False, last_only=True)[0, -1]
    target_id = ms.encode(target, stoi)[0]
    rank = int((logits > logits[target_id]).sum().item()) + 1
    return {
        "logit": round(float(logits[target_id]), 3),
        "rank": rank,
        "top": itos[int(logits.argmax())],
        "target_piece": itos[target_id],
    }


rows = []
for kind, value, other_kind, other_value in TRIALS:
    states = {}
    for semantic_update in (True, False):
        state = write(canonical(kind, value), None, semantic_update)
        state = write(canonical(other_kind, other_value), state, semantic_update)
        states[semantic_update] = state
    for form, template in FORMS.items():
        prompt = template.format(topic=kind)
        semantic = probe(prompt, states[True], value)
        disabled = probe(prompt, states[False], value)
        rows.append({
            "kind": kind,
            "form": form,
            "semantic": semantic,
            "disabled": disabled,
            "delta": round(semantic["logit"] - disabled["logit"], 3),
        })

summary = {}
for form in FORMS:
    form_rows = [row for row in rows if row["form"] == form]
    summary[form] = {
        "avg_delta": round(sum(row["delta"] for row in form_rows) / len(form_rows), 3),
        "semantic_avg_rank": round(sum(row["semantic"]["rank"] for row in form_rows) / len(form_rows), 2),
        "disabled_avg_rank": round(sum(row["disabled"]["rank"] for row in form_rows) / len(form_rows), 2),
        "semantic_top_correct": sum(row["semantic"]["top"] == row["semantic"]["target_piece"] for row in form_rows),
        "disabled_top_correct": sum(row["disabled"]["top"] == row["disabled"]["target_piece"] for row in form_rows),
        "total": len(form_rows),
    }
result = {"checkpoint": str(CHECKPOINT), "summary": summary, "rows": rows}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
