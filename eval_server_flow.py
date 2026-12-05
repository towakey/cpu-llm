"""End-to-end server-flow regression test: the exact deployment interaction pattern.

teach -> recall -> correct -> re-recall -> noise-resistance, through MemoryEngine.
Writes JSON results for stable inspection.
"""
import sys, io, json
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import torch

from memory_server import MemoryEngine

CKPT = sys.argv[1] if len(sys.argv) > 1 else "checkpoints/cpu_delta_japanese_wiki_iter14.pt"
NL = chr(10)

eng = MemoryEngine(checkpoint_path=Path(CKPT), memory_path=Path("/tmp/eval_flow_mem.json"))
Path("/tmp/eval_flow_mem.json").unlink(missing_ok=True)
eng = MemoryEngine(checkpoint_path=Path(CKPT), memory_path=Path("/tmp/eval_flow_mem.json"))

steps = [
    ("teach", "ユーザー: 覚えてください。私の好きな食べ物はカレーです。" + NL + "応答: ", ["カレー"], ["覚え", "承知", "了解"]),
    ("recall", "ユーザー: 私の好きな食べ物は何ですか" + NL + "応答: ", ["カレー"], None),
    ("noise", "ユーザー: 今日はいい天気ですね" + NL + "応答: ", [], None),
    ("recall_after_noise", "ユーザー: 私の好きな食べ物は何ですか" + NL + "応答: ", ["カレー"], None),
    ("correct", "ユーザー: 訂正します。私の好きな食べ物はうどんに変更します。" + NL + "応答: ", [], ["更新", "承知", "了解", "うどん"]),
    ("re_recall", "ユーザー: 私の好きな食べ物は何ですか" + NL + "応答: ", ["うどん"], None),
    ("greet", "ユーザー: こんにちは" + NL + "応答: ", ["こんにちは"], None),
]

rows = []
for label, prompt, must_contain, ack_any in steps:
    out = eng.generate(prompt, max_tokens=36)
    text = out[0]
    ok = all(c in text for c in must_contain) if must_contain else (any(a in text for a in ack_any) if ack_any else True)
    echo = text.count("応答:") > 0 or text.count("ユーザー:") > 0
    rows.append({"step": label, "output": text[:60], "content_ok": ok, "echo_degenerate": echo})
    print(f"{'OK ' if ok and not echo else 'FAIL'} {label}: {text[:45]!r}")

passed = sum(1 for r in rows if r["content_ok"] and not r["echo_degenerate"])
print(f"SERVER FLOW: {passed}/{len(rows)} passed")
tag = CKPT.split("/")[-1].replace(".pt", "")
with io.open(f"results/server_flow_{tag}.json", "w", encoding="utf-8") as f:
    json.dump({"checkpoint": CKPT, "rows": rows, "passed": passed, "total": len(rows)}, f, ensure_ascii=False, indent=1)
