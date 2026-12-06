# end-to-end importance decay/cap test
import json
import os
import sys
import threading
import urllib.request
from datetime import date, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_importance_decay.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_importance_decay_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_importance_decay_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_importance_decay_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_importance_decay_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_importance_decay_experience.jsonl")
os.environ["IMPORTANCE_HALF_LIFE_DAYS"] = "7"
os.environ["IMPORTANCE_MAX"] = "8"
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]
topic = "日本語"
value = "かつての日本領だった国"
key = "fact:" + topic
start_day = date(2026, 12, 1)


def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]


def reset():
    srv.memory_state = None
    srv.knowledge_index.clear()
    srv.experience_index.clear()
    srv.importance_index.clear()
    srv.save_knowledge(srv.knowledge_index)
    srv.save_experience_index(srv.experience_index)
    srv.save_importance(srv.importance_index)
    for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
        Path(path).unlink(missing_ok=True)


def cache_access(canonical):
    if srv.memory_state is None:
        return False, 0.0
    cache_ids = srv.memory_state[0][1][3][0].tolist()
    access = srv.memory_state[0][1][4][0]
    for needle in (canonical, canonical[1:]):
        size = len(needle)
        positions = [index for index in range(len(cache_ids) - size + 1) if cache_ids[index:index + size] == needle]
        if positions:
            return True, float(access[positions[0]:positions[0] + size].max().item())
    return False, 0.0


def write_and_query(count):
    reset()
    os.environ["MEMORY_TODAY"] = start_day.isoformat()
    post(f"{topic}は{value}です。")
    for _ in range(count):
        post(f"{topic}とは？")


def measure_access():
    canonical = srv.encode(srv.canonical_fact_text(topic, [value]))
    return cache_access(canonical)


def run_decay(days):
    write_and_query(3)
    srv.memory_state = None
    os.environ["MEMORY_TODAY"] = (start_day + timedelta(days=days)).isoformat()
    actual = post(f"{topic}とは？")
    present, access = measure_access()
    return {
        "days": days,
        "present": present,
        "access": access,
        "importance": srv.importance_value(key),
        "exact": actual == value + "です。",
    }


def run_cap():
    write_and_query(10)
    srv.memory_state = None
    actual = post(f"{topic}とは？")
    present, access = measure_access()
    return {
        "present": present,
        "access": access,
        "importance": srv.importance_value(key),
        "exact": actual == value + "です。",
    }


decay_results = [run_decay(0), run_decay(7), run_decay(14)]
cap_result = run_cap()
server.shutdown()
server.server_close()
payload = {"half_life_days": 7, "max": 8, "decay_results": decay_results, "cap_result": cap_result}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(payload, ensure_ascii=False))
