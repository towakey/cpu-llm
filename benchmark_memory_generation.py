import os
import time
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_tokenkey_readonly2_seed1337.pt")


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
def main():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    meta = checkpoint["meta"]
    model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"], memory_dim=checkpoint.get("memory_dim", 32),
        alpha_scale=checkpoint.get("alpha_scale", 0.001), theta_scale=checkpoint.get("theta_scale", 0.2),
        adaptive=checkpoint.get("adaptive", True), token_key=checkpoint.get("token_key", False),
        memory_after_attention=checkpoint.get("memory_after_attention", False),
        ngram_key=checkpoint.get("ngram_key", False),
        memory_kind=checkpoint.get("memory_kind", "fast"),
    )
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    query_update = checkpoint.get("query_update", True)
    write = encode("ユーザー: 好きな食べ物はすしです。\n応答: はい。◆", meta["stoi"])
    x = torch.tensor([write], dtype=torch.long)
    _, state = model(x, update_memory=True, return_memory_state=True)
    prompt = encode("ユーザー: 好きな食べ物は？\n応答: ", meta["stoi"])
    times = []
    for _ in range(10):
        ids = list(prompt)
        start = time.perf_counter()
        for _step in range(8):
            logits = model(torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long), memory_state=state, update_memory=query_update)
            ids.append(int(torch.argmax(logits[0, -1])))
        times.append((time.perf_counter() - start) / 8)
    print({"checkpoint": CHECKPOINT.name, "query_update": query_update, "median_ms_per_char": round(sorted(times)[5] * 1000, 3)})


if __name__ == "__main__":
    main()
