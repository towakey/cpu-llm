#!/bin/bash
# iter14 evaluation battery: phrasing robustness + retention + capacity + server flow
set -e
CKPT=checkpoints/cpu_delta_japanese_wiki_iter14.pt
echo "=== phrasing robustness ==="
PYTHONIOENCODING=utf-8 /c/Users/kyosg/anaconda3/envs/llava/python.exe eval_phrasing_robustness.py $CKPT 2>/dev/null | tail -13
echo "=== retention @8/16 ==="
PYTHONIOENCODING=utf-8 /c/Users/kyosg/anaconda3/envs/llava/python.exe - $CKPT <<'PYEOF' 2>/dev/null
import sys, torch, random
import torch.nn.functional as F
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM
torch.set_num_threads(8)
random.seed(0); torch.manual_seed(0)
BLOCK = 64
ckpt = torch.load(sys.argv[1] if len(sys.argv) > 1 else 'checkpoints/cpu_delta_japanese_wiki_iter14.pt', weights_only=False, map_location='cpu')
cfg = CPUDeltaConfig(**{k: v for k, v in ckpt['config'].items() if k in CPUDeltaConfig.__dataclass_fields__})
model = CPUDeltaLM(cfg); model.load_state_dict(ckpt['model_state']); model.eval()
train_chunks = torch.load('data/wiki_pretrain/train_chunks.pt', weights_only=False)
def read_windows(windows, memory=None):
    losses, mem = [], memory
    for ids in windows:
        x = torch.tensor([ids[:-1]]); y = torch.tensor([ids[1:]])
        with torch.no_grad():
            logits, mem = model(x, memory_state=mem, update_memory=True, return_memory_state=True)
            losses.append(F.cross_entropy(logits.view(-1, logits.size(-1)), y.view(-1)).item())
    return losses, mem
for NW in [8, 16]:
    gains = []
    for trial in range(5):
        while True:
            art = random.choice(train_chunks)
            if len(art) >= (BLOCK+1)*NW + 2: break
        start = random.randint(0, len(art)-(BLOCK+1)*NW-1)
        passage = [art[start+i*(BLOCK+1): start+(i+1)*(BLOCK+1)] for i in range(NW)]
        if any(len(w) != BLOCK+1 for w in passage): continue
        f, mem = read_windows(passage)
        s, _ = read_windows(passage, memory=mem)
        gains.append(sum(f)/len(f) - sum(s)/len(s))
    print(f'gain@{NW}w: {sum(gains)/len(gains):+.3f}')
# beta stats after sparsity training
mb = model.memory_block
art = random.choice([c for c in train_chunks if len(c) > 300])
x = torch.tensor([art[:256]], dtype=torch.long)
with torch.no_grad():
    h = model.tok_emb(x)
    for block in model.conv_pre:
        h = block(h)
    z = mb.ln(h)
    gates = mb.gate_proj(z)
    beta = torch.sigmoid(gates[..., :mb.n_heads])
    print(f'beta stats: mean={beta.mean():.3f} p10={beta.quantile(0.1):.3f} p90={beta.quantile(0.9):.3f} frac<0.05={(beta<0.05).float().mean():.2f}')
PYEOF
echo "=== capacity ==="
CKPT=$CKPT TRIALS=8 /c/Users/kyosg/anaconda3/envs/llava/python.exe memory_capacity.py 2>/dev/null | grep -E "n_facts|recall_exact" | paste - - | head -10
echo "=== server flow ==="
PYTHONIOENCODING=utf-8 /c/Users/kyosg/anaconda3/envs/llava/python.exe eval_server_flow.py $CKPT 2>/dev/null | tail -9
echo "=== fast/persist head analysis ==="
PYTHONIOENCODING=utf-8 /c/Users/kyosg/anaconda3/envs/llava/python.exe - <<'PYEOF' 2>/dev/null
import torch, random
import torch.nn.functional as F
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM
torch.set_num_threads(4)
random.seed(0); torch.manual_seed(0)
ckpt = torch.load('checkpoints/cpu_delta_japanese_wiki_iter14.pt', weights_only=False, map_location='cpu')
cfg = CPUDeltaConfig(**{k: v for k, v in ckpt['config'].items() if k in CPUDeltaConfig.__dataclass_fields__})
model = CPUDeltaLM(cfg); model.load_state_dict(ckpt['model_state']); model.eval()
mb = model.memory_block
train_chunks = torch.load('data/wiki_pretrain/train_chunks.pt', weights_only=False)
art = random.choice([c for c in train_chunks if len(c) > 300])
x = torch.tensor([art[:256]], dtype=torch.long)
with torch.no_grad():
    h = model.tok_emb(x)
    for block in model.conv_pre:
        h = block(h)
    z = mb.ln(h)
    gates = mb.gate_proj(z)
    beta = torch.sigmoid(gates[..., :mb.n_heads]).transpose(1, 2)
    alpha = torch.sigmoid(gates[..., mb.n_heads:2*mb.n_heads]).transpose(1, 2) * mb.alpha_scales
    gamma = 1.0 - alpha
print(f'n_heads={mb.n_heads} fast={mb.n_fast_heads} persist={mb.n_persist_heads}')
for hidx in range(mb.n_heads):
    kind = 'FAST' if hidx < mb.n_fast_heads else 'PERSIST'
    b, g = beta[0, hidx], gamma[0, hidx]
    hl = torch.log(torch.tensor(0.5)) / torch.log(g.mean().clamp(max=0.99999))
    print(f'head{hidx} ({kind}): beta mean={b.mean():.3f} | gamma mean={g.mean():.5f} | half-life~{hl:.0f} tok')
PYEOF
