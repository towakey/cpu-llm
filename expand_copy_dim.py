import os
import torch

SRC = os.environ.get("SRC", "checkpoints/japanese_greedy256_mem64_delimrepeatkey2_seed1337.pt")
DST = os.environ.get("DST", "checkpoints/japanese_greedy256_mem80_copy48_init.pt")
MEMORY_DIM = int(os.environ.get("MEMORY_DIM", "80"))
COPY_DIM = int(os.environ.get("COPY_DIM", "48"))

checkpoint = torch.load(SRC, map_location="cpu", weights_only=False)
state = checkpoint["model_state"]
old_dim = checkpoint.get("memory_dim", 64)
old_copy = checkpoint.get("copy_dim") or old_dim // 2
old_sem = old_dim - old_copy
new_sem = MEMORY_DIM - COPY_DIM
assert new_sem == old_sem, (new_sem, old_sem)
out = {}
for key, value in state.items():
    if key.startswith("blocks.4.c") and key.endswith("weight") and value.ndim == 2 and value.shape[0] == old_copy:
        expanded = torch.zeros(COPY_DIM, value.shape[1], dtype=value.dtype)
        expanded[:old_copy] = value
        if COPY_DIM > old_copy:
            expanded[old_copy:] = torch.randn(COPY_DIM - old_copy, value.shape[1]) * 0.01
        out[key] = expanded
    elif key == "blocks.4.out_proj.weight":
        expanded = torch.zeros(value.shape[0], MEMORY_DIM, dtype=value.dtype)
        expanded[:, :old_sem] = value[:, :old_sem]
        expanded[:, new_sem:new_sem + old_copy] = value[:, old_sem:old_sem + old_copy]
        out[key] = expanded
    else:
        out[key] = value
checkpoint["model_state"] = out
checkpoint["memory_dim"] = MEMORY_DIM
checkpoint["copy_dim"] = COPY_DIM
torch.save(checkpoint, DST)
print({"dst": DST, "memory_dim": MEMORY_DIM, "copy_dim": COPY_DIM, "semantic_dim": new_sem})
