# end-to-end capacity test: persistent index reconsolidation should defeat copy-cache eviction
import json
import os
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_hierarchical_memory.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_hierarchical_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_hierarchical_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_hierarchical_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_hierarchical_experience.jsonl")
os.environ["MAX_COPY_ENTRIES"] = os.environ.get("TEST_MAX_COPY_ENTRIES", "160")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]

def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 80}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"], time.perf_counter() - started

facts = [
    ("映画", "家族で見るもの"),
    ("音楽", "騒がしいもの"),
    ("本", "知識を得るもの"),
    ("東京", "大きな都市"),
    ("猫", "小さな動物"),
    ("寿司", "酢飯の料理"),
    ("電車", "駅に停まる乗り物"),
    ("山", "高い地形"),
    ("川", "水が流れる場所"),
    ("海", "広い塩水"),
]
for topic, value in facts:
    post(f"{topic}は{value}です。")

base_state = (srv.clone_part(srv.memory_state[0]), srv.clone_part(srv.memory_state[1]))
base_entries = int(srv.memory_state[0][1][0].size(1))

def query_all():
    rows = []
    total_latency = 0.0
    for topic, value in facts:
        actual, latency = post(f"{topic}とは？")
        total_latency += latency
        rows.append({"topic": topic, "expected": value + "です。", "actual": actual, "exact": actual == value + "です。"})
    entries = int(srv.memory_state[0][1][0].size(1))
    return rows, entries, total_latency / len(facts)

srv.memory_state = (srv.clone_part(base_state[0]), srv.clone_part(base_state[1]))
srv.RECONSOLIDATION_ENABLED = False
without_rows, without_entries, without_latency = query_all()

srv.memory_state = (srv.clone_part(base_state[0]), srv.clone_part(base_state[1]))
srv.RECONSOLIDATION_ENABLED = True
with_rows, with_entries, with_latency = query_all()

server.shutdown()
server.server_close()
result = {
    "cap": int(os.environ["MAX_COPY_ENTRIES"]),
    "base_entries": base_entries,
    "without_reconsolidation": {"exact_count": sum(row["exact"] for row in without_rows), "entries": without_entries, "mean_latency_s": round(without_latency, 4), "rows": without_rows},
    "with_reconsolidation": {"exact_count": sum(row["exact"] for row in with_rows), "entries": with_entries, "mean_latency_s": round(with_latency, 4), "rows": with_rows},
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False))
