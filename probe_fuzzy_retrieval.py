"""End-to-end fuzzy retrieval robustness: which query variations still hit memory?

The neural write encoder's real product job is fuzzy retrieval (exact matches are
parser-normalized anyway). This probes variation classes and measures hit quality.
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


# seed
post("好きな果物はりんごです")
post("昨日映画を見た")

cases = [
    # (name, query, expected substring or None for honest-unknown)
    ("exact_fact", "好きな果物は？", "りんご"),
    ("fact_casual", "好きな果物って何？", "りんご"),
    ("fact_particle_drop", "好きな果物は何？", "りんご"),
    ("fact_desuka", "好きな果物は何ですか？", "りんご"),
    ("fact_typo", "好きな果もは？", None),
    ("exact_event", "映画の経験は？", "映画を見た"),
    ("event_whatdid", "昨日何をした？", "映画"),
    ("event_casual", "映画見たっけ？", "映画を見た"),
    ("event_synonym", "ムービーの経験は？", None),
]

rows = []
for name, query, expected in cases:
    reply = post(query)
    unknown = "知りません" in reply or "覚えていません" in reply
    hit = (expected in reply) if expected else False
    rows.append({"name": name, "query": query, "reply": reply[:60], "unknown": unknown, "hit": hit})

server.shutdown()
server.server_close()
result = {"cases": rows, "hits": sum(1 for r in rows if r["hit"]), "total": len(rows)}
out = Path("results/fuzzy_retrieval_probe.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
for r in rows:
    print(f"{r['name']:20} hit={r['hit']} unknown={r['unknown']} | {r['reply'][:40]}")
print(json.dumps({"hits": result["hits"], "total": result["total"]}))
