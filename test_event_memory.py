# probe whether non-fact event episodes can use the copy cache through a canonical experience schema
import json
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import test_memory_scaling as ms
from probe_memory_speed import CHECKPOINT, build

RESULT = ROOT / os.environ.get("RESULT", "results/event_memory.json")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
events = [
    ("映画", "昨日映画を見ました"),
    ("食事", "今朝寿司を食べました"),
]

def run(chain_direct):
    model = build(checkpoint)
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.copy_chain_boost = 2.0 if chain_direct else 0.0
            block.copy_direct_boost = 16.0 if chain_direct else 0.0
            block.copy_direct_threshold = 0.5
            block.copy_direct_hidden_min = 0.18
    model.eval()
    state = None
    for topic, event in events:
        state = ms.update(model, f"ユーザー: {topic}の経験は？\n応答: {event}。◆\n", stoi, state)
    rows = []
    for topic, event in events:
        expected = event + "。"
        actual = ms.generate(model, stoi, itos, f"{topic}の経験は？", state, max_tokens=80)
        rows.append({"topic": topic, "expected": expected, "actual": actual, "exact": actual == expected})
    return {"chain_direct": chain_direct, "exact": sum(row["exact"] for row in rows), "rows": rows}

rows = [run(False), run(True)]
result = {"rows": rows}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({str(row["chain_direct"]): [row["exact"], len(events)] for row in rows}, ensure_ascii=False))
