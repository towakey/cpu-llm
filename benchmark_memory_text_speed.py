import os
import time
from pathlib import Path

import torch

import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_attmem64_userwrite_seed1337.pt")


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
    stoi = meta["stoi"]
    itos = meta["itos"]
    model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"], memory_dim=checkpoint.get("memory_dim", 32),
        alpha_scale=checkpoint.get("alpha_scale", 0.001), theta_scale=checkpoint.get("theta_scale", 0.2),
        adaptive=checkpoint.get("adaptive", True), token_key=checkpoint.get("token_key", False),
        memory_after_attention=checkpoint.get("memory_after_attention", False),
        ngram_key=checkpoint.get("ngram_key", False), trigram_key=checkpoint.get("trigram_key", False),
        token_value=checkpoint.get("token_value", False),
        sparse_key=checkpoint.get("sparse_key", False),
        random_key_dim=checkpoint.get("random_key_dim", 0),
        multiscale_key=checkpoint.get("multiscale_key", False),
        sparse_order=checkpoint.get("sparse_order", 2),
        hybrid_key=checkpoint.get("hybrid_key", False),
        repeat_key=checkpoint.get("repeat_key", False), copy_dim=checkpoint.get("copy_dim"), context_key=checkpoint.get("context_key", False), length_key=checkpoint.get("length_key", False), token_lengths=[len(itos[i]) for i in range(meta["vocab_size"])], copy_cache=checkpoint.get("copy_cache", False), cache_gate=checkpoint.get("cache_gate", False), hidden_key=checkpoint.get("hidden_key", False), hidden_key_dim=checkpoint.get("hidden_key_dim"), split_key_score=checkpoint.get("split_key_score", False), memory_kind=checkpoint.get("memory_kind", "fast"),
    )
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    query_update = checkpoint.get("query_update", True)
    write = encode("ユーザー: 好きな食べ物はすしです。\n", stoi)
    _, state = model(torch.tensor([write], dtype=torch.long), update_memory=True, return_memory_state=True)
    prompt = encode("ユーザー: 好きな食べ物は？\n応答: ", stoi)
    rows = []
    for _ in range(10):
        ids = list(prompt)
        output = []
        start = time.perf_counter()
        for _step in range(12):
            logits = model(torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long), memory_state=state, update_memory=query_update, last_only=not query_update)
            next_id = int(torch.argmax(logits[0, -1]))
            if next_id == stoi["◆"]:
                break
            output.append(next_id)
            ids.append(next_id)
        elapsed = time.perf_counter() - start
        text = "".join(itos[i] for i in output).strip()
        rows.append((elapsed, len(output), len(text), text))
    rows.sort()
    elapsed, tokens, chars, text = rows[len(rows) // 2]
    print({"checkpoint": CHECKPOINT.name, "ms_per_token": round(elapsed / max(tokens, 1) * 1000, 3), "ms_per_char": round(elapsed / max(chars, 1) * 1000, 3), "tokens": tokens, "chars": chars, "text": text})


if __name__ == "__main__":
    main()
