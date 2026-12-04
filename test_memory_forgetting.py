import json
import os
from pathlib import Path

import torch

import arch_compare as ac
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM
from test_persistent_memory import PAIRS, encode, probe

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/conv3_next_memory_multitask_seed1337.pt")
RESULT_PATH = ROOT / os.environ.get("RESULT", "results/memory_forgetting_test.json")
SURPRISE_THRESHOLD = os.environ.get("SURPRISE_THRESHOLD")


@torch.no_grad()
def update(model, stoi, state, text):
    ids = encode(text, stoi)
    if SURPRISE_THRESHOLD is not None and hasattr(model, "commit_memory"):
        return model.commit_memory(ids, memory_state=state, surprise_threshold=float(SURPRISE_THRESHOLD))
    x = torch.tensor([ids], dtype=torch.long)
    _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True)
    return state


@torch.no_grad()
def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    meta = checkpoint["meta"]
    if checkpoint.get("arch") == "cpu_delta_lm":
        model = CPUDeltaLM(CPUDeltaConfig(**checkpoint["config"]))
    else:
        model = ac.TinyConvGqaNextMemory(
            meta["vocab_size"],
            memory_dim=checkpoint.get("memory_dim", 32),
            alpha_scale=checkpoint.get("alpha_scale", 0.001),
            theta_scale=checkpoint.get("theta_scale", 0.1),
            adaptive=checkpoint.get("adaptive", False),
        )
    state = dict(checkpoint["model_state"])
    if "attn.q_proj.weight" in state:
        for key in list(state.keys()):
            if key.startswith("attn."):
                state["attn.0." + key[len("attn."):]] = state.pop(key)
    model.load_state_dict(state, strict=False)
    model.eval()
    stoi = meta["stoi"]

    episode = "".join(key + value for key, value in PAIRS) * 4
    state = update(model, stoi, None, episode)
    stages = []
    noise = "the wind and rain upon the stones "
    applied = 0
    for steps in [0, 1, 4, 16]:
        while applied < steps:
            state = update(model, stoi, state, noise * 2)
            applied += 1
        rows = [probe(model, stoi, state, key, value) for key, value in PAIRS]
        stages.append({
            "noise_episodes": steps,
            "mean_probability": sum(row["probability"] for row in rows) / len(rows),
            "correct_top": sum(row["correct_top"] for row in rows),
            "rows": rows,
        })

    before_rewrite = [probe(model, stoi, state, key, value) for key, value in PAIRS]
    state = update(model, stoi, state, "Qa" * 12)
    after_rewrite = probe(model, stoi, state, "Q", "z")
    rewritten = probe(model, stoi, state, "Q", "a")

    result = {
        "checkpoint": str(CHECKPOINT),
        "stages": stages,
        "rewrite": {
            "old_value_before": before_rewrite[0]["probability"],
            "old_value_after": after_rewrite["probability"],
            "new_value_after": rewritten["probability"],
            "new_value_top": rewritten["top_id"] == stoi["a"],
        },
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
