# realistic mixed-environment stress benchmark (Q23追記3: "実運用の混合環境こそが真のベンチマーク"):
# interleave knowledge queries (from committed wiki569 index), personal fact writes/rewrites,
# noise chatter, and event writes in one continuous conversation; measure per-category exact rates
import json
import os
import random
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_realworld_stress.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "stress_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "stress_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "stress_importance.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "stress_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "stress_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["IMPORTANCE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)
# isolation: copy the committed knowledge into the test path so repeated runs do not contaminate production state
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
def chat(content, forget=False):
    history.append({"role": "user", "content": content})
    body = json.dumps({"messages": list(history), "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        ans = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    history.append({"role": "assistant", "content": ans})
    return ans

knowledge = json.loads((ROOT / "hermes_knowledge.json").read_text(encoding="utf-8"))
random.seed(11)
topics = random.sample(list(knowledge.items()), 12)
noise_lines = ["こんにちは", "今日はいい天気ですね", "お腹すいた", "ありがとう", "なるほど"]
rows = []
def check(category, content, expected):
    actual = chat(content)
    rows.append({"category": category, "content": content, "expected": expected, "actual": actual, "exact": actual == expected})
    return actual

# phase 1: interleave personal fact writes with wiki queries and noise
chat("猫は小型の哺乳類です")
chat("猫は夜行性です")
check("wiki", f"{topics[0][0]}について教えて", "と".join(topics[0][1]) + "です。")
chat(random.choice(noise_lines))
chat("犬は哺乳類です")
check("personal", "犬について教えて", "哺乳類です。")
check("wiki", f"{topics[1][0]}について教えて", "と".join(topics[1][1]) + "です。")
check("personal-compound", "猫について教えて", "小型の哺乳類と夜行性です。")
# phase 2: events mixed with knowledge queries
chat("昨日映画を見ました")
chat("今日散歩しました")
check("wiki", f"{topics[2][0]}とは？", "と".join(topics[2][1]) + "です。")
check("event", "映画の経験は？", "昨日映画を見ました。")
chat(random.choice(noise_lines))
check("personal", "犬は何ですか？", "哺乳類です。")
check("wiki", f"{topics[3][0]}を教えて", "と".join(topics[3][1]) + "です。")
# phase 3: rewrite + more wiki
chat("いや、犬は大型の哺乳類です")
check("rewrite", "犬について教えて", "大型の哺乳類です。")
for i in range(4, 8):
    check("wiki", f"{topics[i][0]}について教えて", "と".join(topics[i][1]) + "です。")
check("personal", "猫は何？", "小型の哺乳類と夜行性です。")
# phase 4: depth — many more wiki queries then re-ask early personal facts (long-term retention)
for i in range(8, 12):
    check("wiki-depth", f"{topics[i][0]}について教えて", "と".join(topics[i][1]) + "です。")
check("longterm", "犬について教えて", "大型の哺乳類です。")
check("longterm", "猫について教えて", "小型の哺乳類と夜行性です。")
check("event", "映画の経験は？", "昨日映画を見ました。")

# phase 5: paraphrase variation on personal facts (wrong lock-in frontier) + time-series contradiction
check("paraphrase", "犬とは？", "大型の哺乳類です。")
check("paraphrase", "猫は何ですか？", "小型の哺乳類と夜行性です。")
chat("いや、猫は小型の哺乳類ではなく大型猫科動物です")
check("correction-seq", "猫について教えて", "大型猫科動物です。")
check("aftermath", "犬について教えて", "大型の哺乳類です。")
check("paraphrase", "犬のこと教えて", "大型の哺乳類です。")
check("paraphrase", "犬はなに？", "大型の哺乳類です。")
check("paraphrase", "猫ってなんですか？", "大型猫科動物です。")
# casual write forms: なんだ copula and って topic marker must extract the same value
chat("兎は小型の哺乳類なんだ")
check("writeform", "兎は何ですか？", "小型の哺乳類です。")
chat("狐って夜行性です")
check("writeform", "狐ってなに？", "夜行性です。")
chat("狸はかわいい")
check("writeform", "狸は何ですか？", "かわいいです。")
chat("鼠は小動物だよ")
check("writeform", "鼠は何ですか？", "小動物です。")
chat("豹は夜行性です!")
check("writeform", "豹は何ですか？", "夜行性です。")
chat("昨日図鑑を読んだ!")
check("event", "図鑑の経験は？", "昨日図鑑を読んだ。")
check("noise", "ありがとう!", "どういたしまして。")
check("paraphrase", "犬は？", "大型の哺乳類です。")
check("paraphrase", "猫？", "大型猫科動物です。")
# broader natural query coverage; the regex must strip modifiers rather than absorb them into topic
for query in (
    "犬の意味は？",
    "犬の意味を教えて",
    "犬について詳しく教えて",
    "犬を詳しく教えて",
    "犬が知りたい",
    "犬のこと知りたい",
    "犬ってどんなもの？",
    "犬って何か教えて",
    "犬って何なのか教えて",
    "犬のことを説明して",
    "犬について説明してほしい",
    "犬を詳しく説明して",
    "犬について教えてください",
    "犬を教えてください",
    "犬のこと教えてください",
    "犬について説明してください",
    "犬について教えてくれる？",
    "犬を教えてもらえる？",
    "犬について教えていただけますか？",
    "犬って何か教えてくれる？",
    "犬は何か教えてください",
    "犬の意味を教えてください",
    "犬について詳しく教えてください",
    "犬を詳しく説明してください",
    "犬とはなんですか？",
    "犬はどんなものですか？",
    "犬ってどういう意味ですか？",
    "犬の意味って何？",
    "犬についておしえて",
    "犬をおしえて",
    "犬って何かおしえて",
    "犬は何かおしえて",
    "犬についておしえてください",
    "犬をおしえてくれる？",
    "犬を知っている？",
    "犬って知っている？",
    "犬の意味がわからない",
    "犬の意味が分かりません",
    "犬の意味がわからないです",
    "犬は何?",
    "犬は何? ",
    "犬って何?",
    "犬の意味は?",
    "犬を知っている?",
    "犬について教えてもらえる?",
):
    check("paraphrase", query, "大型の哺乳類です。")

server.shutdown()
server.server_close()
summary = {}
for row in rows:
    summary.setdefault(row["category"], {"exact": 0, "total": 0})
    summary[row["category"]]["total"] += 1
    summary[row["category"]]["exact"] += 1 if row["exact"] else 0
out = {"summary": summary, "failures": [r for r in rows if not r["exact"]], "rows": len(rows), "weather_noise_not_fact": "今日" not in srv.knowledge_index}
RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
for f in out["failures"][:6]:
    print("FAIL", f["category"], f["content"][:20], "exp:", f["expected"][:24], "got:", repr(f["actual"][:24]))
