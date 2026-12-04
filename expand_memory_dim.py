import os
import torch
import arch_compare as ac

SRC = os.environ.get("SRC", "checkpoints/japanese_greedy256_mem64_tri_seed1337.pt")
DST = os.environ.get("DST", "checkpoints/japanese_greedy256_mem96_init.pt")
NEW_DIM = int(os.environ.get("NEW_DIM", "96"))

source = torch.load(SRC, map_location="cpu", weights_only=False)
old_dim = source["memory_dim"]
meta = source["meta"]
model = ac.TinyConvGqaNextMemory(meta["vocab_size"], memory_dim=NEW_DIM, alpha_scale=source.get("alpha_scale", 0.001), theta_scale=source.get("theta_scale", 0.2), adaptive=source.get("adaptive", True), token_key=source.get("token_key", False), memory_after_attention=source.get("memory_after_attention", False), ngram_key=source.get("ngram_key", False), trigram_key=source.get("trigram_key", False), token_value=source.get("token_value", False), sparse_key=source.get("sparse_key", False), memory_kind=source.get("memory_kind", "fast"))
state = model.state_dict()
for key, value in list(state.items()):
    if key not in source["model_state"]:
        continue
    old = source["model_state"][key]
    if old.shape == value.shape:
        state[key] = old
    elif key.startswith("blocks.4.") and old.ndim == 2 and value.ndim == 2:
        expanded = torch.zeros_like(value)
        rows = min(old.shape[0], value.shape[0], old_dim if old.shape[0] == old_dim else old.shape[0])
        cols = min(old.shape[1], value.shape[1])
        if old.shape[0] == old_dim and value.shape[0] == NEW_DIM:
            rows = old_dim
        if old.shape[1] == old_dim and value.shape[1] == NEW_DIM:
            cols = old_dim
        expanded[:rows, :cols] = old[:rows, :cols]
        state[key] = expanded
model.load_state_dict(state)
checkpoint = dict(source)
checkpoint["model_state"] = model.state_dict()
checkpoint["memory_dim"] = NEW_DIM
checkpoint["expanded_from"] = SRC
torch.save(checkpoint, DST)
print({"src": SRC, "dst": DST, "memory_dim": NEW_DIM})
