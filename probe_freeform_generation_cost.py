# profile cache-size-dependent cost of non-locked generation
import json
import os
import time
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms
from ingest_wiki_facts import parse_topics

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/freeform_generation_cost.json")
STEPS = int(os.environ.get("PROBE_STEPS", "30"))
REPS = int(os.environ.get("PROBE_REPS", "2"))
os.environ.setdefault("MAX_COPY_ENTRIES", "20000")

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
model.eval()


def clone_part(part):
    if isinstance(part, tuple):
        return tuple(clone_part(x) for x in part)
    return part.clone()


def write_wiki_state(limit):
    state = None
    snapshot80 = None
    written = 0
    start = time.perf_counter()
    for topic, aspects in parse_topics(limit).items():
        value = "と".join(aspects)
        state = ms.update(model, f"ユーザー: 好きな{topic}は？\n応答: {value}です。◆\n", stoi, state)
        written += 1
        if written == 80:
            snapshot80 = (clone_part(state[0]), clone_part(state[1]))
    return state, snapshot80, time.perf_counter() - start


@torch.no_grad()
def timed_forward(prompt, state, require_match=False):
    ids0 = ms.encode(prompt, stoi)
    block = next((block for block in model.blocks if hasattr(block, "copy_require_episode_match")), None)
    times = []
    for _ in range(REPS):
        ids = list(ids0)
        model.decode_cache = None
        if block is not None:
            block.copy_require_episode_match = require_match
            block.copy_episode_bias = None
            block.chain_prev_batched = None
        start = time.perf_counter()
        for _step in range(STEPS):
            x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
            logits = model(x, memory_state=state, update_memory=False, last_only=True)
            ids.append(int(torch.argmax(logits[0, -1])))
        times.append((time.perf_counter() - start) / STEPS * 1000)
    return min(times), "".join(itos[i] for i in ids[len(ids0):])


@torch.no_grad()
def timed_server_generate(prompt, state, reps=5):
    times = []
    for _ in range(reps):
        start = time.perf_counter()
        text = ms.generate(model, stoi, itos, prompt, state, max_tokens=120)
        times.append(time.perf_counter() - start)
    return min(times), text


def main():
    state300, state80, write_elapsed = write_wiki_state(300)
    states = {"empty": None, "wiki80": state80, "wiki300": state300}
    prompts = {
        "unmatched_query": "ユーザー: 好きな未知は？\n応答: ",
        "greeting": "ユーザー: こんにちは\n応答: ",
        "free_question": "ユーザー: 今日の感想は？\n応答: ",
    }
    rows = []
    for prompt_name, prompt in prompts.items():
        for state_name, state in states.items():
            for require_match in ([True, False] if prompt_name == "unmatched_query" else [False]):
                ms_token, text = timed_forward(prompt, state, require_match)
                rows.append({
                    "prompt": prompt_name,
                    "state": state_name,
                    "cache_entries": 0 if state is None else int(state[0][1][0].size(1)),
                    "require_match": require_match,
                    "ms_per_token": round(ms_token, 3),
                    "sample": text[:40],
                })
    first_topic = next(iter(parse_topics(1)))
    exact_sec, exact_text = timed_server_generate(f"好きな{first_topic}は？", state300)
    result = {
        "checkpoint": str(CHECKPOINT),
        "steps": STEPS,
        "reps": REPS,
        "write_elapsed_sec": round(write_elapsed, 3),
        "cache_entries": {name: (0 if state is None else int(state[0][1][0].size(1))) for name, state in states.items()},
        "rows": rows,
        "exact_server_generate": {"sec": round(exact_sec, 4), "text": exact_text},
        "note": "timed_forward ignores EOS and measures fixed-length decode upper bound; exact_server_generate uses normal direct replay",
    }
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
