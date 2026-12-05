# diagnostic: how long a value can the copy cache hold and recall?
import os
import random
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms
from test_memory_manyfacts import update_selective

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy512_mem64_v6_seed1337.pt")

random.seed(3)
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
if hasattr(model.blocks[4], "max_copy_entries"):
    model.blocks[4].max_copy_entries = 4096
model.eval()

chars = [ch for ch in "あいうえおかきくけこさしすせそたちつてとなにぬねのまみむめもやゆよ" if ch in stoi]
results = []
for length in [12, 16, 20, 24, 32, 40]:
    hits = 0
    trials = 5
    for _ in range(trials):
        kind = "".join(random.choice(chars) for _ in range(3))
        value = "".join(random.choice(chars) for _ in range(length))
        write_text = "ユーザー: 好きな{0}は？\n応答: {1}です。◆\n".format(kind, value)
        state = update_selective(model, write_text, stoi)
        out = ms.generate(model, stoi, itos, "好きな{0}は？".format(kind), state)
        if out.strip() == value + "です。":
            hits += 1
    results.append((length, hits, trials))
    print("len{0}: {1}/{2}".format(length, hits, trials))
