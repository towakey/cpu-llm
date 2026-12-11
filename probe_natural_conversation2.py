"""Natural conversation diagnostic round 2: realistic utterances, find remaining leaks.

Focus: inputs a real pilot user would type, especially casual variations around
already-supported intents. Flags garbage (short nonsense), wrong retrieval, or
honest-fallback where retrieval should work.
"""
import json
import os
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

_tmp = Path(tempfile.mkdtemp())
os.environ["MEMORY_PATH"] = str(_tmp / "memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(_tmp / "knowledge.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(_tmp / "index.json")
os.environ["IMPORTANCE_PATH"] = str(_tmp / "importance.json")
os.environ["EXPERIENCE_PATH"] = str(_tmp / "exp.jsonl")

import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]


def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())["choices"][0]["message"]["content"]


# seed realistic state
post("好きな果物はりんごです")
post("昨日映画を見た")
post("今日寿司を食べた")
post("明日歯医者に行く予定です")

cases = [
    # casual fact write/query variations
    ("write_casual_desune", "好きな色は青ですね", None),
    ("write_casual_da", "好きな動物は猫だ", "はい。"),
    ("write_tte", "好きな食べ物って寿司なんだ", None),
    ("query_nanka", "好きな果物なんかあったっけ？", None),
    # event natural variations
    ("event_polite_write", "昨日映画を見ました", "はい。"),
    ("event_casual_query2", "映画見た？", None),
    ("event_when", "いつ映画を見た？", None),
    ("event_whatdo_yesterday", "昨日何した？", None),
    ("event_nothing", "昨日何もしてない", None),
    # correction casual
    ("correct_casual", "やっぱ今日寿司食べてない", None),
    ("correct_simple", "いや、食べてない", None),
    # plans
    ("plan_cancel_casual", "やっぱ明日歯医者行かない", None),
    ("plan_query_casual", "明日なんかある？", None),
    # meta
    ("what_remember", "何を覚えてる？", None),
    ("who_are_you", "あなたは誰？", None),
    # misc natural
    ("thanks_after", "ありがとう", "どういたしまして。"),
    ("yes_no_question", "映画は面白かった？", None),
]

rows = []
for name, utterance, expected in cases:
    reply = post(utterance)
    garbage = len(reply) <= 4 and not reply.startswith(("はい", "いいえ")) and "。" not in reply
    fallback = "上手く答えられません" in reply
    unknown = "知りません" in reply or "覚えていません" in reply
    rows.append({
        "name": name, "utterance": utterance, "reply": reply[:70],
        "garbage": garbage, "fallback": fallback, "unknown": unknown,
        "expected": expected, "exact": (reply == expected) if expected else None,
    })

server.shutdown()
server.server_close()
result = {"cases": rows}
out = Path("results/natural_conversation2_probe.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
for r in rows:
    flags = "".join(f for f, v in (("GARBAGE ", r["garbage"]), ("FALLBACK ", r["fallback"]), ("UNKNOWN ", r["unknown"])) if v)
    print(f"{r['name']:22} {flags:24} | {r['utterance'][:20]} -> {r['reply'][:40]}")
