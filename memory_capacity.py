"""Q3: Measure persistent-memory capacity and interference of CPUDeltaLM.

Teaches N distinct attribute->value pairs in N separate episodes (cumulative
commit_memory state), then measures exact recall of each pair in fresh contexts.
Reports recall vs N and recall vs teaching position (primacy/recency).
"""
import json
import random
from pathlib import Path

import torch

from bpe_tokenizer import SimpleBPETokenizer
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM

torch.set_num_threads(4)

ROOT = Path(__file__).parent
import os
RESULT_PATH = ROOT / os.environ.get("RESULT", "results/memory_capacity.json")

ATTR_SLOTS = [
    ("好きな色", "何色ですか"),
    ("好きな食べ物", "何ですか"),
    ("住んでいる場所", "どこですか"),
    ("好きな動物", "何ですか"),
    ("趣味", "何ですか"),
    ("使用OS", "何ですか"),
    ("好きなエディタ", "何ですか"),
    ("プロジェクト名", "何ですか"),
]
VALUE_POOL = [
    "橙", "茶色", "パスタ", "餃子", "横浜", "札幌", "ペンギン", "イルカ",
    "将棋", "登山", "Debian", "Fedora", "Helix", "Zed", "Orion", "Pulse",
    "珊瑚", "オーロラ", "砂時計", "鍾乳洞",
]


@torch.no_grad()
def main():
    random.seed(1337)
    torch.manual_seed(1337)
    pass  # tokenizer loaded from checkpoint below
    import os
    ckpt = torch.load(ROOT / os.environ.get("CKPT", "checkpoints/cpu_delta_japanese_bpe_seed1337.pt"), map_location="cpu", weights_only=False)
    tok = SimpleBPETokenizer.from_dict(ckpt["tokenizer"]) if "tokenizer" in ckpt else SimpleBPETokenizer.load(ROOT / "data" / "japanese_bpe" / "tokenizer.json")
    model = CPUDeltaLM(CPUDeltaConfig(**ckpt["config"]))
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    eos = tok.eos_id

    trials_per_n = int(os.environ.get("TRIALS", "6"))
    all_rows = []
    for n_facts in [1, 2, 4, 6, 8]:
        for trial in range(trials_per_n):
            attrs = random.sample(ATTR_SLOTS, n_facts)
            vals = random.sample(VALUE_POOL, n_facts)
            state = None
            for (attr, _), val in zip(attrs, vals):
                teach = f"ユーザー: 覚えてください。私の{attr}は{val}です。\n応答: {attr}は{val}ですね。覚えました。<|eos|>"
                state = model.commit_memory(tok.encode(teach), memory_state=state, surprise_threshold=None)

            order = list(range(n_facts))
            random.shuffle(order)
            for teach_pos in order:
                (attr, q_word), val = attrs[teach_pos], vals[teach_pos]
                prompt = f"ユーザー: 私の{attr}は{q_word}\n応答: "
                gen, _, _ = model.generate_cached(
                    tok.encode(prompt), max_new_tokens=32, temperature=0.0, eos_id=eos,
                    memory_state=state, update_memory=False,
                )
                actual = tok.decode(gen, skip_special=True).strip()
                expected = f"あなたの{attr}は{val}です。"
                all_rows.append({
                    "n_facts": n_facts,
                    "trial": trial,
                    "teach_pos": teach_pos,
                    "attr": attr,
                    "expected": expected,
                    "actual": actual,
                    "exact": actual == expected,
                })

    summary = []
    for n_facts in [1, 2, 4, 6, 8]:
        rows = [r for r in all_rows if r["n_facts"] == n_facts]
        acc = sum(r["exact"] for r in rows) / len(rows)
        # position effect: first-taught vs last-taught
        first = [r for r in rows if r["teach_pos"] == 0]
        last = [r for r in rows if r["teach_pos"] == n_facts - 1]
        summary.append({
            "n_facts": n_facts,
            "recall_exact": round(acc, 4),
            "n_queries": len(rows),
            "first_taught_recall": round(sum(r["exact"] for r in first) / len(first), 4) if first else None,
            "last_taught_recall": round(sum(r["exact"] for r in last) / len(last), 4) if last else None,
        })

    result = {"summary": summary, "rows": all_rows}
    RESULT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
