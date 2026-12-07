import torch

import test_memory_scaling as ms
import test_write_only_update as tw


ms.QUERY_UPDATE = False
model, stoi = tw.build_model()
checkpoint = torch.load(tw.CHECKPOINT, map_location="cpu", weights_only=False)
itos = checkpoint["meta"]["itos"]

state = ms.update(model, "ユーザー: 好きな食べ物は？\n応答: すしです。◆\n", stoi)
expected = ms.generate(model, stoi, itos, "好きな食べ物は？", state, max_tokens=30)
model.incremental_decode = True
model.decode_cache = None
actual = ms.generate(model, stoi, itos, "好きな食べ物は？", state, max_tokens=30)
assert actual == expected, (actual, expected)

vocab = model.head.out_features
torch.manual_seed(0)
for _ in range(3):
    seq = torch.randint(0, vocab, (1, 24))
    model.incremental_decode = False
    baseline = []
    with torch.no_grad():
        for end in range(1, seq.size(1) + 1):
            baseline.append(model(seq[:, :end], update_memory=False, last_only=True)[0, -1])
    model.incremental_decode = True
    model.decode_cache = None
    with torch.no_grad():
        for end, base_logits in enumerate(baseline, start=1):
            logits = model(seq[:, :end], update_memory=False, last_only=True)[0, -1]
            assert torch.argmax(logits).item() == torch.argmax(base_logits).item()
            assert torch.max(torch.abs(logits - base_logits)).item() < 2e-5

print("incremental decode: exact match")
