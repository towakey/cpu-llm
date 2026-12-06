# crowding stress: many personal facts interleaved with knowledge queries in one long conversation.
# measures retention of personal memory at realistic scale — the crowding frontier (Q19/Q23追記3)
import json
import os
import random
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_crowding_stress.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "crowd_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "crowd_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "crowd_importance.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "crowd_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "crowd_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["IMPORTANCE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)
committed = ROOT / "hermes_knowledge.json"
if committed.exists():
    import shutil
    shutil.copy(committed, os.environ["KNOWLEDGE_PATH"])

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]

history = []
def chat(content):
    history.append({"role": "user", "content": content})
    body = json.dumps({"messages": list(history), "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        ans = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    history.append({"role": "assistant", "content": ans})
    return ans

FACTS = [
    ("好きな食べ物", "寿司"), ("好きな色", "青"), ("好きな動物", "猫"), ("好きな映画", "千と千尋"),
    ("好きな音楽", "ジャズ"), ("好きな本", "ノルウェイの森"), ("好きな季節", "秋"), ("好きな飲み物", "コーヒー"),
    ("好きなスポーツ", "テニス"), ("好きな都市", "京都"), ("兄の名前", "太郎"), ("母の名前", "花子"),
    ("誕生日", "3月15日"), ("好きな野菜", "トマト"), ("好きな果物", "みかん"), ("ペットの名前", "ポチ"),
    ("好きなゲーム", "チェス"), ("好きな場所", "図書館"), ("好きな科目", "物理"), ("通勤手段", "電車"),
]
knowledge = json.loads((ROOT / "hermes_knowledge.json").read_text(encoding="utf-8"))
random.seed(17)
wiki_sample = random.sample(list(knowledge.items()), 10)

rows = []
def check(category, content, expected):
    actual = chat(content)
    rows.append({"category": category, "content": content, "expected": expected, "actual": actual, "exact": actual == expected})

# write 20 personal facts, each followed by one knowledge query + noise interleave
noise = ["なるほど", "そうなんですね", "へー", "ありがとう"]
for i, ((kind, value), (topic, aspects)) in enumerate(zip(FACTS, wiki_sample * 2)):
    chat(f"{kind}は{value}です" if not kind.endswith("名前") and kind not in ("誕生日", "通勤手段") else f"{kind}は{value}です")
    if i % 3 == 0:
        check("wiki-interleave", f"{topic}について教えて", "と".join(aspects) + "です。")
    if i % 4 == 0:
        chat(random.choice(noise))

# now recall every personal fact
for kind, value in FACTS:
    check("recall", f"{kind}について教えて" if not kind.startswith("好きな") else f"{kind}は？", f"{value}です。")

server.shutdown()
server.server_close()
summary = {}
for row in rows:
    summary.setdefault(row["category"], {"exact": 0, "total": 0})
    summary[row["category"]]["total"] += 1
    summary[row["category"]]["exact"] += 1 if row["exact"] else 0
out = {"summary": summary, "failures": [{"kind": r["content"], "expected": r["expected"], "actual": r["actual"]} for r in rows if not r["exact"]][:10], "rows": len(rows)}
RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
for f in out["failures"][:5]:
    print("FAIL", f["kind"][:16], "exp:", f["expected"][:20], "got:", repr(f["actual"][:24]))
