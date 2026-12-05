# qualitative fluency probe: free-form responses to open questions
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy512_mem64_v6_seed1337.pt")

PROMPTS = [
    "東京とは何ですか",
    "猫について教えて",
    "日本の首都はどこですか",
    "今日の天気はどうですか",
    "好きな食べ物は何ですか",
]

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

import tokutil
for prompt in PROMPTS:
    ids = tokutil.encode("ユーザー: " + prompt + "\n応答: ", stoi)
    output = []
    for _ in range(60):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = model(x, update_memory=False)
        if os.environ.get("TEMPERATURE"):
            vec = logits[0, -1].clone()
            for t in set(output[-8:]):
                vec[t] -= 6.0
            next_id = int(torch.multinomial(torch.softmax(vec / float(os.environ["TEMPERATURE"]), dim=-1), 1))
        else:
            next_id = int(torch.argmax(logits[0, -1]))
        if next_id == stoi["◆"]:
            break
        output.append(next_id)
        ids.append(next_id)
    print(prompt, "->", repr(tokutil.decode(output, itos).strip()))
