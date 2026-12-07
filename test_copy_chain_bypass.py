import torch

import test_memory_scaling as ms
import test_write_only_update as tw
import tokutil


ms.QUERY_UPDATE = False
model, stoi = tw.build_model()
checkpoint = torch.load(tw.CHECKPOINT, map_location="cpu", weights_only=False)
itos = checkpoint["meta"]["itos"]
state = ms.update(model, "ユーザー: 好きな食べ物は？\n応答: すしと天ぷらです。◆\n", stoi)
block = next(b for b in model.blocks if hasattr(b, "direct_chain_token"))
block.copy_chain_direct_bypass = True

original_forward = model.forward
calls = [0]

def counted_forward(*args, **kwargs):
    calls[0] += 1
    return original_forward(*args, **kwargs)

model.forward = counted_forward
try:
    actual = ms.generate(model, stoi, itos, "好きな食べ物は？", state, max_tokens=30)
finally:
    model.forward = original_forward

assert actual == "すしと天ぷらです。", actual
assert len(tokutil.encode(actual, stoi)) >= 5
assert calls[0] == 0, calls[0]
assert ms.generate(model, stoi, itos, "好きな食べ物は？", state, max_tokens=2) == "すし"
print("copy chain bypass: exact match")
