# validate committed-knowledge retrieval: sample ingested topics, query via server pipeline,
# measure exact answer rate fresh and after cache eviction (reconsolidation path)
import json
import os
import random
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]

def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]

knowledge = json.loads((ROOT / "hermes_knowledge.json").read_text(encoding="utf-8"))
random.seed(3)
sample = random.sample(list(knowledge.items()), min(30, len(knowledge)))
rows = []
for topic, aspects in sample:
    expected = "と".join(aspects) + "です。"
    fresh = post(f"{topic}について教えて")
    srv.memory_state = None  # force cache-miss: tests index reconsolidation path
    evicted = post(f"{topic}について教えて")
    rows.append({"topic": topic, "expected": expected, "fresh": fresh, "fresh_exact": fresh == expected, "evicted": evicted, "evicted_exact": evicted == expected})
server.shutdown()
server.server_close()
out = {
    "total_index_topics": len(knowledge),
    "sampled": len(rows),
    "fresh_exact": sum(1 for r in rows if r["fresh_exact"]),
    "evicted_exact": sum(1 for r in rows if r["evicted_exact"]),
    "failures": [{"topic": r["topic"], "expected": r["expected"], "fresh": r["fresh"], "evicted": r["evicted"]} for r in rows if not (r["fresh_exact"] and r["evicted_exact"])][:8],
}
Path("results/knowledge_validation.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "failures"}, ensure_ascii=False))
for f in out["failures"][:4]:
    print("FAIL", f["topic"], "exp:", f["expected"][:30], "got:", repr(f["fresh"][:30]), "/", repr(f["evicted"][:30]))
