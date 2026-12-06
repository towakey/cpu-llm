# verify wrong partial-topic recall is not access-reinforced, and test an episode-match copy gate
import json
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import test_memory_scaling as ms
from probe_memory_speed import CHECKPOINT, build

RESULT = ROOT / os.environ.get("RESULT", "results/access_reinforcement.json")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
expected = "かつての日本領だった国です。"

def access_max(state):
    return float(state[0][1][4].max().item())

def run(require_match):
    model = build(checkpoint)
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.copy_chain_boost = 2.0
            block.copy_direct_boost = 16.0
            block.copy_direct_threshold = 0.5
            block.copy_direct_hidden_min = 0.18
            block.copy_episode_eos_token_id = stoi.get("◆", -1)
            block.copy_require_episode_match = require_match
    model.eval()
    state = ms.update(model, "ユーザー: 好きな日本語は？\n応答: かつての日本領だった国です。◆\n", stoi, None)
    before = access_max(state)
    wrong = ms.generate(model, stoi, itos, "好きな日本語教育は？", state, max_tokens=80)
    after_wrong = access_max(state)
    correct = ms.generate(model, stoi, itos, "好きな日本語は？", state, max_tokens=80)
    after_correct = access_max(state)
    return {
        "require_match": require_match,
        "before": before,
        "wrong_actual": wrong,
        "wrong_exact": wrong == expected,
        "after_wrong": after_wrong,
        "correct_actual": correct,
        "correct_exact": correct == expected,
        "after_correct": after_correct,
        "wrong_reinforced": after_wrong > before,
        "correct_reinforced": after_correct > after_wrong,
    }

rows = [run(False), run(True)]
result = {"expected": expected, "rows": rows}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
