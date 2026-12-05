"""Measure robustness of memory write/recall across diverse user phrasings.

Teach phrasing variants: commit FULL turn (prompt + generated ack + eos) into memory,
then query in fresh context with update_memory=False (harness-equivalent measurement).
"""
import sys
import torch

from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM
from bpe_tokenizer import SimpleBPETokenizer

torch.set_num_threads(8)

CKPT = sys.argv[1] if len(sys.argv) > 1 else "checkpoints/cpu_delta_japanese_wiki_iter13.pt"

TEACH_VARIANTS = [
    "覚えてください。私の好きな食べ物は{val}です。",          # originally trained
    "私の好きな食べ物は{val}です。覚えてください。",            # iter13 trained
    "私の好きな食べ物は{val}です。覚えておいてください。",      # iter13 trained
    "覚えておいて。私の好きな食べ物は{val}です。",              # iter13 trained
    "私の好きな食べ物は{val}です。忘れないでください。",        # iter13 trained
    "私の好きな食べ物は{val}です。メモして。",                  # iter13 trained
    "私の好きな食べ物は{val}だよ。覚えといて。",                # UNTRAINED casual
    "私の好きな食べ物は{val}です。頭に入れておいてください。",  # UNTRAINED
]

QUERY_VARIANTS = [
    "私の好きな食べ物は何ですか",
    "私の好きな食べ物を教えてください",
    "好きな食べ物は何でしたっけ",
]

ckpt = torch.load(CKPT, weights_only=False, map_location="cpu")
cfg = CPUDeltaConfig(**{k: v for k, v in ckpt["config"].items() if k in CPUDeltaConfig.__dataclass_fields__})
model = CPUDeltaLM(cfg)
model.load_state_dict(ckpt["model_state"])
model.eval()
tok = SimpleBPETokenizer.from_dict(ckpt["tokenizer"])
eos = tok.eos_id

def gen(prompt_ids, memory_state=None, update=True, max_new=40):
    ids, _, _ = model.generate_cached(prompt_ids, max_new_tokens=max_new, temperature=0.0,
                                      eos_id=eos, memory_state=memory_state, update_memory=update)
    return ids

VALUE = "カレー"
NL = chr(10)
results = []
for teach_tmpl in TEACH_VARIANTS:
    teach_text = teach_tmpl.format(val=VALUE)
    teach_ids = tok.encode(f"ユーザー: {teach_text}{NL}応答: ")
    ack_ids = gen(teach_ids, memory_state=None)
    ack = tok.decode(ack_ids, skip_special=True).strip()
    mem = model.commit_memory(teach_ids + ack_ids + [eos], memory_state=None, surprise_threshold=None)
    mem_only = (mem[0], None)
    q_ids = tok.encode(f"ユーザー: 私の好きな食べ物は何ですか{NL}応答: ")
    rec_ids = gen(q_ids, memory_state=mem_only, update=False)
    rec = tok.decode(rec_ids, skip_special=True).strip()
    hit = VALUE in rec
    degenerate = not any('\u3040' <= ch <= '\u30ff' or '\u4e00' <= ch <= '\u9fff' for ch in ack[:8])
    results.append({"teach": teach_text, "ack": ack[:50], "recall": rec[:50], "hit": hit, "ack_degenerate": degenerate})
    print(f"{'HIT ' if hit else 'miss'} [{'DEGEN' if degenerate else 'ok'}] {teach_text[:30]} -> rec: {rec[:30]}", flush=True)

print("--- query variants (trained teach format) ---", flush=True)
teach_text = TEACH_VARIANTS[0].format(val=VALUE)
tq = tok.encode(f"ユーザー: {teach_text}{NL}応答: ")
tack = gen(tq, memory_state=None)
mem = model.commit_memory(tq + tack + [eos], memory_state=None, surprise_threshold=None)
mem_only = (mem[0], None)
qrows = []
for q in QUERY_VARIANTS:
    rec_ids = gen(tok.encode(f"ユーザー: {q}{NL}応答: "), memory_state=mem_only, update=False)
    rec = tok.decode(rec_ids, skip_special=True).strip()
    qrows.append({"query": q, "recall": rec[:50], "hit": VALUE in rec})
    print(f"{'HIT ' if VALUE in rec else 'miss'} {q} -> {rec[:35]}", flush=True)

hits = sum(1 for r in results if r["hit"])
degens = sum(1 for r in results if r["ack_degenerate"])
qhits = sum(1 for r in qrows if r["hit"])
print(f"SUMMARY: teach recall hits {hits}/{len(results)}, degenerate acks {degens}/{len(results)}, query hits {qhits}/{len(qrows)}")

import json, io as _io
tag = CKPT.split("/")[-1].replace(".pt", "")
with _io.open(f"results/phrasing_{tag}.json", "w", encoding="utf-8") as f:
    json.dump({"checkpoint": CKPT, "teach_rows": results, "query_rows": qrows,
               "hits": hits, "degens": degens, "qhits": qhits}, f, ensure_ascii=False, indent=1)
