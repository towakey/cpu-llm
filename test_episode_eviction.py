# mixed-importance eviction benchmark: reinforce a few facts, then crowd the cache with one-shot facts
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

CAP = int(os.environ.get("MAX_COPY_ENTRIES", "240"))
IMPORTANT = int(os.environ.get("IMPORTANT_FACTS", "4"))
FILLER = int(os.environ.get("FILLER_FACTS", "10"))
RESULT = ROOT / os.environ.get("RESULT", "results/episode_eviction.json")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
topics = list(parse_topics(IMPORTANT + FILLER).items())


def configure(model, episode_eviction):
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.max_copy_entries = CAP
            block.copy_chain_boost = 2.0
            block.copy_direct_boost = 16.0
            block.copy_direct_threshold = 0.5
            block.copy_direct_hidden_min = 0.18
            block.copy_episode_eviction = episode_eviction
            block.copy_episode_eos_token_id = stoi.get("◆", -1)


def write_fact(model, state, topic, aspects):
    value = "と".join(aspects)
    return ms.update(model, f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n", stoi, state)


def run(episode_eviction):
    model = build(checkpoint)
    configure(model, episode_eviction)
    model.eval()
    state = None
    important = topics[:IMPORTANT]
    filler = topics[IMPORTANT:IMPORTANT + FILLER]
    for topic, aspects in important:
        state = write_fact(model, state, topic, aspects)
    # each important fact is recalled once before crowding, marking the whole episode as useful
    for topic, _ in important:
        ms.generate(model, stoi, itos, f"好きな{topic}は？", state, max_tokens=80)
    for topic, aspects in filler:
        state = write_fact(model, state, topic, aspects)
    rows = []
    for topic, aspects in important:
        expected = "と".join(aspects) + "です。"
        actual = ms.generate(model, stoi, itos, f"好きな{topic}は？", state, max_tokens=80)
        rows.append({"topic": topic, "expected": expected, "actual": actual, "exact": actual == expected})
    return {
        "episode_eviction": episode_eviction,
        "exact": sum(row["exact"] for row in rows),
        "total": len(rows),
        "entries": int(state[0][1][2].shape[1]),
        "rows": rows,
    }


results = [run(False), run(True)]
payload = {"cap": CAP, "important": IMPORTANT, "filler": FILLER, "results": results}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({str(row["episode_eviction"]): [row["exact"], row["total"], row["entries"]] for row in results}, ensure_ascii=False))
