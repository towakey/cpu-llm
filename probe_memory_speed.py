import os
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parent))
import arch_compare as ac
import test_memory_scaling as ms
from ingest_wiki_facts import parse_topics

CHECKPOINT = "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt"
TOPICS = int(os.environ.get("WIKI_TOPICS", "160"))
QUERIES = int(os.environ.get("SPEED_QUERIES", "10"))


def build(checkpoint):
    meta = checkpoint["meta"]
    itos = meta["itos"]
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
    return model


def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    ms.QUERY_UPDATE = checkpoint.get("query_update", True)
    meta = checkpoint["meta"]
    stoi, itos = meta["stoi"], meta["itos"]
    topics = parse_topics(TOPICS)
    rows = []
    for cap in [int(x) for x in os.environ.get("CAPS", "4096,8192").split(",")]:
        model = build(checkpoint)
        model.blocks[4].max_copy_entries = cap
        for block in model.blocks:
            if hasattr(block, "copy_chain_boost"):
                block.copy_chain_boost = 2.0
                block.copy_direct_boost = 16.0
                block.copy_direct_threshold = 0.5
                block.copy_direct_hidden_min = 0.18
        state = None
        write_start = time.perf_counter()
        for topic, aspects in topics.items():
            text = "ユーザー: 好きな" + topic + "は？\n応答: " + "と".join(aspects) + "です。◆\n"
            state = ms.update(model, text, stoi, state)
        write_time = time.perf_counter() - write_start
        entries = int(state[0][1][2].shape[1])
        times = []
        for topic in list(topics)[-QUERIES:]:
            start = time.perf_counter()
            ms.generate(model, stoi, itos, "好きな" + topic + "は？", state, max_tokens=60)
            times.append(time.perf_counter() - start)
        rows.append({"cap": cap, "entries": entries, "write_s": write_time, "query_s": sum(times) / len(times), "queries": len(times)})
        print(rows[-1], flush=True)


if __name__ == "__main__":
    main()
