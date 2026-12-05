"""Q1/Q3: selective rewrite in a crowded memory.

Teach N facts, then rewrite ONE of them, then verify:
  (a) rewritten fact recalls the NEW value (rewrite success)
  (b) other facts still recall their OLD values (no collateral interference)
"""
import json
import random
from pathlib import Path

import torch

from bpe_tokenizer import SimpleBPETokenizer
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM
from memory_capacity import ATTR_SLOTS, VALUE_POOL

torch.set_num_threads(4)
ROOT = Path(__file__).parent


@torch.no_grad()
def main():
    random.seed(777)
    torch.manual_seed(777)
    pass  # tokenizer loaded from checkpoint below
    import os
    ckpt = torch.load(ROOT / os.environ.get("CKPT", "checkpoints/cpu_delta_japanese_bpe_seed1337.pt"), map_location="cpu", weights_only=False)
    tok = SimpleBPETokenizer.from_dict(ckpt["tokenizer"]) if "tokenizer" in ckpt else SimpleBPETokenizer.load(ROOT / "data" / "japanese_bpe" / "tokenizer.json")
    model = CPUDeltaLM(CPUDeltaConfig(**ckpt["config"]))
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    eos = tok.eos_id

    rows = []
    for n_facts in [2, 4]:
        for trial in range(6):
            attrs = random.sample(ATTR_SLOTS, n_facts)
            vals = random.sample(VALUE_POOL, n_facts)
            state = None
            for (attr, _), val in zip(attrs, vals):
                teach = f"ユーザー: 覚えてください。私の{attr}は{val}です。\n応答: {attr}は{val}ですね。覚えました。<|eos|>"
                state = model.commit_memory(tok.encode(teach), memory_state=state, surprise_threshold=None)

            # rewrite fact at position 1 with a fresh value
            rw_pos = 1
            rw_attr, rw_q = attrs[rw_pos]
            rw_newval = random.choice([v for v in VALUE_POOL if v not in vals])
            rewrite = f"ユーザー: 訂正します。私の{rw_attr}は{rw_newval}に変更します。\n応答: 了解です。{rw_attr}を{rw_newval}に更新しました。<|eos|>"
            state = model.commit_memory(tok.encode(rewrite), memory_state=state, surprise_threshold=None)

            for pos in range(n_facts):
                (attr, q_word), val = attrs[pos], vals[pos]
                prompt = f"ユーザー: 私の{attr}は{q_word}\n応答: "
                gen, _, _ = model.generate_cached(
                    tok.encode(prompt), max_new_tokens=32, temperature=0.0, eos_id=eos,
                    memory_state=state, update_memory=False,
                )
                actual = tok.decode(gen, skip_special=True).strip()
                if pos == rw_pos:
                    expected = f"あなたの{attr}は{rw_newval}です。"
                    kind = "rewritten"
                else:
                    expected = f"あなたの{attr}は{val}です。"
                    kind = "bystander"
                rows.append({
                    "n_facts": n_facts, "trial": trial, "pos": pos, "kind": kind,
                    "attr": attr, "expected": expected, "actual": actual, "exact": actual == expected,
                })

    summary = []
    for n_facts in [2, 4]:
        sub = [r for r in rows if r["n_facts"] == n_facts]
        rw = [r for r in sub if r["kind"] == "rewritten"]
        by = [r for r in sub if r["kind"] == "bystander"]
        summary.append({
            "n_facts": n_facts,
            "rewrite_success": round(sum(r["exact"] for r in rw) / len(rw), 4),
            "bystander_retention": round(sum(r["exact"] for r in by) / len(by), 4),
        })
    out = {"summary": summary, "rows": rows}
    (ROOT / os.environ.get("RESULT", "results/memory_rewrite_selective.json")).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
