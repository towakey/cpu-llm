# rewrite importance benchmark: updated facts should survive one-shot crowding better than unreferenced facts
import json
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import test_memory_scaling as ms
from ingest_wiki_facts import parse_topics
from probe_memory_speed import CHECKPOINT, build

CAP = int(os.environ.get("MAX_COPY_ENTRIES", "180"))
FILLER = int(os.environ.get("FILLER_FACTS", "12"))
RESULT = ROOT / os.environ.get("RESULT", "results/rewrite_importance.json")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
topics = list(parse_topics(FILLER + 1).items())
rewrite_topic, rewrite_aspects = topics[0]
fillers = topics[1:]
base_value = "と".join(rewrite_aspects)
latest_value = base_value + "と訂正"


def configure(model, rewrite_boost):
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.max_copy_entries = CAP
            block.copy_chain_boost = 2.0
            block.copy_direct_boost = 16.0
            block.copy_direct_threshold = 0.5
            block.copy_direct_hidden_min = 0.18
            block.copy_episode_eviction = True
            block.copy_episode_compaction = True
            block.copy_rewrite_boost = rewrite_boost
            block.copy_episode_eos_token_id = stoi.get("◆", -1)
            block.copy_episode_prompt_end_token_id = stoi.get("は？\n応答: ", -1)
            block.copy_episode_prompt_start_token_id = stoi.get("ユーザー: ", -1)
            block.copy_episode_separator_token_id = stoi.get("\n", -1)


def write_fact(model, state, topic, value, force_write):
    ids = ms.encode(f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n", stoi)
    for start in range(0, len(ids), ms.ac.BLOCK_SIZE - 1):
        x = torch.tensor([ids[start:start + ms.ac.BLOCK_SIZE]], dtype=torch.long)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, copy_write_force=force_write)
    return state


def run(rewrite_boost, force_write):
    model = build(checkpoint)
    configure(model, rewrite_boost)
    model.eval()
    state = None
    state = write_fact(model, state, rewrite_topic, base_value, force_write)
    state = write_fact(model, state, rewrite_topic, latest_value, force_write)
    for topic, aspects in fillers:
        state = write_fact(model, state, topic, "と".join(aspects), force_write)
    expected = latest_value + "です。"
    actual = ms.generate(model, stoi, itos, f"好きな{rewrite_topic}は？", state, max_tokens=100)
    access = state[0][1][4][0]
    return {
        "rewrite_boost": rewrite_boost,
        "force_write": force_write,
        "topic": rewrite_topic,
        "expected": expected,
        "actual": actual,
        "exact": actual == expected,
        "entries": int(state[0][1][2].shape[1]),
        "max_access": float(access.max().item()) if access.numel() else 0.0,
    }


results = [run(boost, force) for force in (False, True) for boost in (0.0, 1.0)]
payload = {"cap": CAP, "filler": FILLER, "results": results}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({f"force={row['force_write']},boost={row['rewrite_boost']}": [row["exact"], row["entries"], row["max_access"], row["actual"]] for row in results}, ensure_ascii=False))
