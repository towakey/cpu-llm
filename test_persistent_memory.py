import json
import os
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/conv3_next_memory_multitask_seed1337.pt")
RESULT_PATH = ROOT / os.environ.get("RESULT", "results/persistent_memory_test.json")

PAIRS = [("Q", "z"), ("R", "x"), ("S", "c")]


def encode(text, stoi):
    ids = []
    pos = 0
    max_len = max((len(token) for token in stoi), default=1)
    while pos < len(text):
        for size in range(min(max_len, len(text) - pos), 0, -1):
            piece = text[pos:pos + size]
            if piece in stoi:
                ids.append(stoi[piece])
                pos += size
                break
        else:
            ids.append(stoi.get(chr(10), 0))
            pos += 1
    return ids


@torch.no_grad()
def probe(model, stoi, state, key, value):
    noise = "aaaaaaaaaaaaaaaa"
    ids = encode(noise, stoi) + [0, stoi[key]]
    x = torch.tensor([ids], dtype=torch.long)
    logits = model(x, memory_state=state, update_memory=False)
    probs = torch.softmax(logits[0, -1], dim=-1)
    value_id = stoi[value]
    top_id = probs.argmax().item()
    return {
        "key": key,
        "value": value,
        "probability": probs[value_id].item(),
        "rank": int((probs > probs[value_id]).sum().item()) + 1,
        "top_id": top_id,
        "correct_top": top_id == value_id,
    }


@torch.no_grad()
def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    meta = checkpoint["meta"]
    model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"],
        memory_dim=checkpoint.get("memory_dim", 32),
        alpha_scale=checkpoint.get("alpha_scale", 0.001),
        theta_scale=checkpoint.get("theta_scale", 0.1),
        adaptive=checkpoint.get("adaptive", False),
    )
    model.load_state_dict(checkpoint["model_state"], strict=False)
    model.eval()
    stoi = meta["stoi"]

    before = [probe(model, stoi, None, key, value) for key, value in PAIRS]
    episode = "".join(key + value for key, value in PAIRS) * 4
    ids = encode(episode, stoi)
    x = torch.tensor([ids], dtype=torch.long)
    _, state = model(x, memory_state=None, update_memory=True, return_memory_state=True)
    after = [probe(model, stoi, state, key, value) for key, value in PAIRS]

    result = {
        "checkpoint": str(CHECKPOINT),
        "episode": episode,
        "before": before,
        "after": after,
        "mean_probability_before": sum(row["probability"] for row in before) / len(before),
        "mean_probability_after": sum(row["probability"] for row in after) / len(after),
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
