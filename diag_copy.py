import json
import random
from pathlib import Path

import torch

from bpe_tokenizer import SimpleBPETokenizer
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM

torch.set_num_threads(4)
random.seed(0)
torch.manual_seed(0)

ROOT = Path(__file__).parent
tok = SimpleBPETokenizer.load(ROOT / "data" / "japanese_bpe" / "tokenizer.json")
ckpt = torch.load(ROOT / "checkpoints" / "cpu_delta_japanese_bpe_seed1337.pt", map_location="cpu", weights_only=False)
cfg = CPUDeltaConfig(**ckpt["config"])
model = CPUDeltaLM(cfg)
model.load_state_dict(ckpt["model_state"])
model.eval()

eos = tok.eos_id
special_end = len(tok.special_tokens)

# 1. How long are holdout value spans in tokens?
eval_examples = json.loads((ROOT / "data/japanese_bpe/eval_examples.json").read_text(encoding="utf-8"))
print("=== holdout value token lengths ===")
import re
for ex in eval_examples[:8]:
    m = re.search(r"は(.+?)です。", ex["prompt"])
    if m:
        val = m.group(1)
        ids = tok.encode(val)
        print(f"value={val!r} tokens={ids} len={len(ids)}")

# 2. 2x2 copy test: format x value type
def build_prompt(attr, q_word, val_ids, fmt):
    if fmt == "trainfmt":
        filler_len = random.randint(0, 10)
        filler = [random.randint(special_end, tok.vocab_size - 1) for _ in range(filler_len)]
        ids = (
            tok.encode(f"ユーザー: 私の{attr}は")
            + val_ids
            + tok.encode("です。\n応答: " + attr + "は")
            + val_ids
            + tok.encode("ですね。覚えました。\nユーザー: ")
            + filler
            + tok.encode(f"\n応答: はい。\nユーザー: 私の{attr}は{q_word}\n応答: ")
        )
    else:  # evalfmt: no middle turn
        ids = (
            tok.encode(f"ユーザー: 私の{attr}は")
            + val_ids
            + tok.encode("です。\n応答: " + attr + "は")
            + val_ids
            + tok.encode(f"ですね。覚えました。\nユーザー: 私の{attr}は{q_word}\n応答: ")
        )
    return ids

ATTR_SLOTS = [
    ("好きな色", "何色ですか"),
    ("好きな食べ物", "何ですか"),
    ("住んでいる場所", "どこですか"),
    ("好きな動物", "何ですか"),
]

def run_copy_test(fmt, val_type, n_trials=24):
    correct = 0
    details = []
    for t in range(n_trials):
        attr, q_word = random.choice(ATTR_SLOTS)
        if val_type == "random":
            span_len = random.randint(1, 4)
            val_ids = [random.randint(special_end, tok.vocab_size - 1) for _ in range(span_len)]
        else:
            # natural holdout words (never in training corpus)
            word = random.choice(["橙", "餃子", "ペンギン", "札幌", "パスタ", "茶色"])
            val_ids = tok.encode(word)
        ids = build_prompt(attr, q_word, val_ids, fmt)
        gen, _, _ = model.generate_cached(ids, max_new_tokens=24, temperature=0.0, eos_id=eos)
        # expected response prefix: あなたの{attr}は + val_ids
        exp_prefix = tok.encode(f"あなたの{attr}は") + val_ids
        got = gen[: len(exp_prefix)]
        ok = got == exp_prefix
        correct += int(ok)
        if t < 3:
            details.append((val_ids, gen[: len(exp_prefix) + 3], ok))
    acc = correct / n_trials
    print(f"{fmt:10s} x {val_type:8s}: copy_prefix_acc = {acc:.2%} ({correct}/{n_trials})")
    for d in details:
        print("   exp_val:", d[0], "got:", d[1], "ok:", d[2])
    return acc

print("\n=== copy accuracy 2x2 ===")
run_copy_test("trainfmt", "random")
run_copy_test("trainfmt", "natural")
run_copy_test("evalfmt", "random")
run_copy_test("evalfmt", "natural")
