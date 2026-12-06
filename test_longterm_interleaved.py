# interleaved long-term memory benchmark: repeated facts, one-shot facts, and rewrites compete under a small cache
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
IMPORTANT_COUNT = 3
FILLER_COUNT = 12
RESULT = ROOT / os.environ.get("RESULT", "results/longterm_interleaved.json")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
topics = list(parse_topics(IMPORTANT_COUNT + 1 + FILLER_COUNT).items())
important = topics[:IMPORTANT_COUNT]
rewrite_topic, rewrite_aspects = topics[IMPORTANT_COUNT]
fillers = topics[IMPORTANT_COUNT + 1:]
suffixes = ["追記一", "追記二", "追記三"]
rewrite_base = "と".join(rewrite_aspects)


def configure(model, eviction, compaction):
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.max_copy_entries = CAP
            block.copy_chain_boost = 2.0
            block.copy_direct_boost = 16.0
            block.copy_direct_threshold = 0.5
            block.copy_direct_hidden_min = 0.18
            block.copy_episode_eviction = eviction
            block.copy_episode_compaction = compaction
            block.copy_episode_eos_token_id = stoi.get("◆", -1)
            block.copy_episode_prompt_end_token_id = stoi.get("は？\n応答: ", -1)


def write_fact(model, state, topic, value):
    return ms.update(model, f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n", stoi, state)


def recall(model, state, topic):
    return ms.generate(model, stoi, itos, f"好きな{topic}は？", state, max_tokens=100)


def evaluate(model, state, topic, value):
    expected = value + "です。"
    actual = recall(model, state, topic)
    return {"topic": topic, "expected": expected, "actual": actual, "exact": actual == expected}


def run(name, eviction, compaction):
    model = build(checkpoint)
    configure(model, eviction, compaction)
    model.eval()
    state = None
    for topic, aspects in important:
        state = write_fact(model, state, topic, "と".join(aspects))
    state = write_fact(model, state, rewrite_topic, rewrite_base)
    for topic, _ in important:
        recall(model, state, topic)
    recall(model, state, rewrite_topic)

    filler_index = 0
    for round_index in range(4):
        for _ in range(3):
            topic, aspects = fillers[filler_index]
            filler_index += 1
            state = write_fact(model, state, topic, "と".join(aspects))
        if round_index < len(suffixes):
            state = write_fact(model, state, rewrite_topic, rewrite_base + "と" + suffixes[round_index])
        recall(model, state, important[round_index % IMPORTANT_COUNT][0])
        if round_index == 1:
            recall(model, state, rewrite_topic)

    important_rows = [evaluate(model, state, topic, "と".join(aspects)) for topic, aspects in important]
    rewrite_value = rewrite_base + "と" + suffixes[-1]
    rewrite_row = evaluate(model, state, rewrite_topic, rewrite_value)
    recent_rows = [evaluate(model, state, topic, "と".join(aspects)) for topic, aspects in fillers[-2:]]
    return {
        "policy": name,
        "important_exact": sum(row["exact"] for row in important_rows),
        "important_total": len(important_rows),
        "rewrite_exact": rewrite_row["exact"],
        "recent_exact": sum(row["exact"] for row in recent_rows),
        "recent_total": len(recent_rows),
        "entries": int(state[0][1][2].shape[1]),
        "important_rows": important_rows,
        "rewrite_row": rewrite_row,
        "recent_rows": recent_rows,
    }


policies = [
    ("fifo", False, False),
    ("compact_fifo", False, True),
    ("frequency", True, True),
]
results = [run(*policy) for policy in policies]
payload = {"cap": CAP, "results": results}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({row["policy"]: [row["important_exact"], row["rewrite_exact"], row["recent_exact"], row["entries"]] for row in results}, ensure_ascii=False))
