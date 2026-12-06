# instrumented probe: what happens at copy continuation positions for shared-prefix values
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import torch
import memory_server as ms
import tokutil
import arch_compare as ac

block = ms.model.blocks[4]
block.copy_debug = []

# write both facts into fresh memory state
state = None
for kind, value in (("あいう", "さくらんぼ"), ("かきく", "さくらもち")):
    canonical = f"ユーザー: 好きな{kind}は？" + chr(10) + f"応答: {value}です。◆" + chr(10)
    state = ms.update_memory(ms.encode(canonical), state)

# generate query response with debug capture
prompt_ids = ms.encode("ユーザー: 好きなかきくは？\n応答: ")
block.copy_debug.clear()
generated = []
context = list(prompt_ids)
gen_positions = []
with torch.no_grad():
    for step in range(20):
        x = torch.tensor([context[-ms.BLOCK_SIZE:]], dtype=torch.long)
        before = len(block.copy_debug)
        logits = ms.model(x, memory_state=state, update_memory=False)
        next_id = int(torch.argmax(logits[:, -1, :]))
        if next_id == ms.stoi.get("◆"):
            break
        generated.append(next_id)
        context.append(next_id)
        gen_positions.append((next_id, len(block.copy_debug) - 1))

print("generated:", repr(tokutil.decode(generated, ms.itos)), "debuglen:", len(block.copy_debug))
# analyze: for each generated token, top entries at the LAST position of that forward pass
for nid, dbg_idx in gen_positions[:8]:
    dbg_idx = min(dbg_idx, len(block.copy_debug) - 1)
    ch = tokutil.decode([nid], ms.itos)
    t, scores, weights = block.copy_debug[dbg_idx]
    top = torch.topk(weights, min(6, weights.numel()))
    entries = [(int(i), round(float(weights[i]), 3)) for i in top.indices]
    print(f"gen '{ch}' top entries: {entries}")
