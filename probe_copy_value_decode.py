# diagnostic: compare head decode with direct nearest-neighbor decode of copied value vectors
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms
from test_memory_manyfacts import update_selective
import tokutil

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")
TEXT = os.environ.get("TEXT", "ソクラテスはアテナイ出身の哲学者です")
TOPIC = os.environ.get("TOPIC", "ソクラテス")
VALUE = os.environ.get("VALUE", "アテナイ出身の哲学者")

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
for block in model.blocks:
    if hasattr(block, "copy_chain_boost"):
        block.copy_chain_boost = float(os.environ.get("COPY_CHAIN_BOOST", "2.0"))
model.eval()
block = model.blocks[4]

write_text = f"ユーザー: 好きな{TOPIC}は？\n応答: {VALUE}です。◆\n"
write_ids = ms.encode(write_text, stoi)
state = update_selective(model, write_text, stoi)
keys, values, valid = state[0][1][:3]
print({"entries": int(valid[0].sum()), "write_tokens": len(write_ids), "value_chars": len(VALUE)})

# nearest-neighbor token decode in copy-value space
with torch.no_grad():
    token_values = block.cv_tok_proj(model.tok_emb.weight)
    token_values = torch.nn.functional.normalize(token_values, dim=-1)
    normed_values = torch.nn.functional.normalize(values[0], dim=-1)
    nn_ids = (normed_values @ token_values.T).argmax(dim=-1)

print("cache value nn decode:", repr(tokutil.decode(nn_ids[valid[0]].tolist(), itos)))

# generation trace: model-emitted token vs winning cache entry and direct value decode
block.copy_debug = []
prompt = f"好きな{TOPIC}は？"
ids = ms.encode("ユーザー: " + prompt + "\n応答: ", stoi)
generated = []
trace = []
with torch.no_grad():
    for _step in range(60):
        before = len(block.copy_debug)
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, memory_state=state, update_memory=False)
        model_id = int(torch.argmax(logits[0, -1]))
        next_id = model_id
        if len(block.copy_debug) > before:
            _t, scores, weights = block.copy_debug[-1]
            entry_weights = weights[1:]
            top_weight, top_entry = entry_weights.max(dim=0)
            nn_id = int(nn_ids[int(top_entry)].item()) if len(nn_ids) else -1
            direct = os.environ.get("DIRECT", "0") == "1" and float(top_weight) >= float(os.environ.get("DIRECT_THRESHOLD", "0.5"))
            if direct and nn_id >= 0:
                next_id = nn_id
            trace.append({
                "step": _step,
                "model_token": itos[model_id] if model_id < len(itos) else "?",
                "chosen_token": itos[next_id] if next_id < len(itos) else "?",
                "entry": int(top_entry),
                "weight": round(float(top_weight), 4),
                "nn_token": itos[nn_id] if 0 <= nn_id < len(itos) else "?",
                "match": nn_id == model_id,
                "gap": round(float(logits[0, -1, model_id] - logits[0, -1, nn_id]), 3) if nn_id >= 0 else None,
                "direct": direct,
                "parts": tuple(round(x, 3) for x in getattr(block, "copy_score_parts_last", (None, None))),
            })
        if next_id == stoi["◆"]:
            break
        generated.append(next_id)
        ids.append(next_id)

print("model decode:", repr(tokutil.decode(generated, itos).strip()))
print("expected:", repr(VALUE + "です。"))
for row in trace[:80]:
    print(row)
