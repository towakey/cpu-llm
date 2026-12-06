# duplicate/rewrite compaction benchmark: repeated updates to one topic must not crowd out older facts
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
VERSIONS = int(os.environ.get("REWRITE_VERSIONS", "5"))
RESULT = ROOT / os.environ.get("RESULT", "results/episode_compaction.json")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")

checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
ms.QUERY_UPDATE = checkpoint.get("query_update", True)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
topics = list(parse_topics(3).items())
important_topic, important_aspects = topics[0]
rewrite_topic, rewrite_aspects = topics[1]


def configure(model, compaction):
    for block in model.blocks:
        if hasattr(block, "copy_chain_boost"):
            block.max_copy_entries = CAP
            block.copy_chain_boost = 2.0
            block.copy_direct_boost = 16.0
            block.copy_direct_threshold = 0.5
            block.copy_direct_hidden_min = 0.18
            block.copy_episode_compaction = compaction
            block.copy_episode_eos_token_id = stoi.get("◆", -1)
            block.copy_episode_prompt_end_token_id = stoi.get("は？\n応答: ", -1)


def write_fact(model, state, topic, value):
    return ms.update(model, f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n", stoi, state)


def run(compaction):
    model = build(checkpoint)
    configure(model, compaction)
    model.eval()
    state = write_fact(model, None, important_topic, "と".join(important_aspects))
    base = "と".join(rewrite_aspects)
    state = write_fact(model, state, rewrite_topic, base)
    # recall once before rewriting; compaction should carry this usage count forward to the newest episode
    ms.generate(model, stoi, itos, f"好きな{rewrite_topic}は？", state, max_tokens=80)
    for version in range(1, VERSIONS):
        # mimic memory_server's compound rewrites: every update writes a new episode with the same prompt
        state = write_fact(model, state, rewrite_topic, base + "と追記" + str(version))
    expected = "と".join(important_aspects) + "です。"
    actual = ms.generate(model, stoi, itos, f"好きな{important_topic}は？", state, max_tokens=80)
    cache_ids = state[0][1][3][0].tolist()
    return {
        "episode_compaction": compaction,
        "expected": expected,
        "actual": actual,
        "exact": actual == expected,
        "entries": len(cache_ids),
        "canonical_prompt_count": sum(token == stoi.get("は？\n応答: ", -2) for token in cache_ids),
        "access_max": float(state[0][1][4][0].max().item()) if len(state[0][1]) > 4 and state[0][1][4].numel() else 0.0,
    }


results = [run(False), run(True)]
payload = {"cap": CAP, "versions": VERSIONS, "important_topic": important_topic, "rewrite_topic": rewrite_topic, "results": results}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({str(row["episode_compaction"]): [row["exact"], row["entries"], row["canonical_prompt_count"], row["access_max"]] for row in results}, ensure_ascii=False))
