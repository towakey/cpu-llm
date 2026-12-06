# inspect rewrite/eviction race: show episode segments and access after each write
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import test_memory_scaling as ms
from ingest_wiki_facts import parse_topics
from probe_memory_speed import CHECKPOINT, build

CAP = int(os.environ.get("MAX_COPY_ENTRIES", "70"))
checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
meta = checkpoint["meta"]
stoi, itos = meta["stoi"], meta["itos"]
topics = list(parse_topics(6).items())
rewrite_topic, rewrite_aspects = topics[0]
fillers = topics[1:]


def decode_ids(ids):
    return "".join(itos[index] for index in ids if index >= 0)


def write_fact(model, state, topic, value, force=True):
    ids = ms.encode(f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n", stoi)
    for start in range(0, len(ids), ms.ac.BLOCK_SIZE - 1):
        x = torch.tensor([ids[start:start + ms.ac.BLOCK_SIZE]], dtype=torch.long)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, copy_write_force=force)
    return state


def snapshot(label, model, state):
    block = next(block for block in model.blocks if hasattr(block, "copy_episode_segments"))
    mem = state[0][1]
    ids = mem[3][0].tolist()
    access = mem[4][0]
    segments = block.copy_episode_segments(mem[3])
    rows = []
    for start, end in segments:
        rows.append({
            "span": [start, end],
            "len": end - start,
            "access": float(access[start:end].max().item()),
            "text": decode_ids(ids[start:end])[:60],
            "complete": ids[end - 1] == block.copy_episode_eos_token_id,
        })
    print(label, "entries", len(ids), "segments", rows)


def main():
    model = build(checkpoint)
    block = next(block for block in model.blocks if hasattr(block, "copy_chain_boost"))
    block.max_copy_entries = CAP
    block.copy_chain_boost = 2.0
    block.copy_direct_boost = 16.0
    block.copy_direct_hidden_min = 0.18
    block.copy_episode_eviction = True
    block.copy_episode_compaction = True
    block.copy_rewrite_boost = 1.0
    block.copy_episode_eos_token_id = stoi.get("◆", -1)
    block.copy_episode_prompt_end_token_id = stoi.get("は？\n応答: ", -1)
    block.copy_episode_prompt_start_token_id = stoi.get("ユーザー: ", -1)
    block.copy_episode_separator_token_id = stoi.get("\n", -1)
    model.eval()

    state = None
    base = "と".join(rewrite_aspects)
    latest = base + "と訂正"
    state = write_fact(model, state, rewrite_topic, base)
    snapshot("base", model, state)
    state = write_fact(model, state, rewrite_topic, latest)
    snapshot("rewrite", model, state)
    for index, (topic, aspects) in enumerate(fillers):
        state = write_fact(model, state, topic, "と".join(aspects))
        snapshot(f"filler{index}", model, state)


if __name__ == "__main__":
    main()
