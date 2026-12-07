# realwiki copy benchmark: ingest first-sentence wiki facts and test exact recall under entry crowding
import json
import os
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import arch_compare as ac
import test_memory_scaling as ms
from ingest_wiki_facts import parse_topics
from test_memory_manyfacts import update_selective

CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/wiki_copy.json")
TOPICS = int(os.environ.get("WIKI_TOPICS", "80"))
WRITE_MODE = os.environ.get("WRITE_MODE", "full")
QUERY_MODE = os.environ.get("QUERY_MODE", "canonical")
QUERY_LIMIT = int(os.environ.get("WIKI_QUERY_LIMIT", "0"))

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
if os.environ.get("MAX_COPY_ENTRIES") and hasattr(model.blocks[4], "max_copy_entries"):
    model.blocks[4].max_copy_entries = int(os.environ["MAX_COPY_ENTRIES"])
for block in model.blocks:
    if hasattr(block, "copy_chain_boost"):
        block.copy_chain_boost = float(os.environ.get("COPY_CHAIN_BOOST", "2.0"))
    if hasattr(block, "copy_direct_boost"):
        block.copy_direct_boost = float(os.environ.get("COPY_DIRECT_BOOST", "16.0"))
        block.copy_direct_threshold = float(os.environ.get("COPY_DIRECT_THRESHOLD", "0.5"))
        block.copy_direct_hidden_min = float(os.environ.get("COPY_DIRECT_HIDDEN_MIN", "0.18"))
model.eval()

topics = parse_topics(TOPICS)
write_start = time.perf_counter()
state = None
facts = {}
for topic, aspects in topics.items():
    value = "と".join(aspects)
    facts[topic] = value
    text = f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n"
    if WRITE_MODE == "selective":
        state = update_selective(model, text, stoi, state)
    else:
        state = ms.update(model, text, stoi, state)
cache_entries = int(state[0][1][0].size(1))
write_elapsed = time.perf_counter() - write_start

def query(topic):
    if QUERY_MODE == "nani":
        return f"{topic}は何？"
    if QUERY_MODE == "oshiete":
        return f"{topic}について教えて"
    if QUERY_MODE == "towa":
        return f"{topic}とは？"
    return f"好きな{topic}は？"


rows = []
query_start = time.perf_counter()
for index, (topic, value) in enumerate(facts.items()):
    if QUERY_LIMIT and len(rows) >= QUERY_LIMIT:
        break
    prompt = query(topic)
    actual = ms.generate(model, stoi, itos, prompt, state, max_tokens=120)
    expected = value + "です。"
    rows.append({"index": index, "topic": topic, "query": prompt, "chars": len(value), "expected": expected, "actual": actual, "exact": actual == expected})
    if index % 10 == 9 or index == len(facts) - 1:
        print({"done": index + 1, "exact": sum(row["exact"] for row in rows)}, flush=True)

query_elapsed = time.perf_counter() - query_start
exact = sum(row["exact"] for row in rows)
result = {
    "checkpoint": str(CHECKPOINT), "topics": len(rows), "written_topics": len(facts), "cache_entries": cache_entries, "write_mode": WRITE_MODE, "query_mode": QUERY_MODE,
    "copy_chain_boost": os.environ.get("COPY_CHAIN_BOOST", "2"),
    "copy_direct_boost": os.environ.get("COPY_DIRECT_BOOST", "0"),
    "copy_direct_hidden_min": os.environ.get("COPY_DIRECT_HIDDEN_MIN", "0"), "query_update": ms.QUERY_UPDATE,
    "write_elapsed_sec": round(write_elapsed, 3), "query_elapsed_sec": round(query_elapsed, 3),
    "exact": exact, "total": len(rows), "rows": rows,
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"exact": exact, "total": len(rows)}, ensure_ascii=False))
