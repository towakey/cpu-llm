# synthetic Zipf workload for importance calibration: hot/cold fact queries under a small copy-cache cap
import json
import os
import random
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/importance_zipf.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "zipf_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "zipf_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "zipf_importance.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "zipf_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "zipf_experience.jsonl")
os.environ["MAX_COPY_ENTRIES"] = os.environ.get("TEST_MAX_COPY_ENTRIES", "512")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["IMPORTANCE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]


def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"], time.perf_counter() - started


def cache_has_canonical(ids):
    if srv.memory_state is None:
        return False
    cache_ids = srv.memory_state[0][1][3][0].tolist()
    for needle in (ids, ids[1:]):
        size = len(needle)
        if any(cache_ids[index:index + size] == needle for index in range(len(cache_ids) - size + 1)):
            return True
    return False


def reset(base):
    srv.memory_state = None
    srv.knowledge_index.clear()
    srv.knowledge_index.update({topic: list(aspects) for topic, aspects in base.items()})
    srv.experience_index.clear()
    srv.importance_index.clear()
    srv.save_knowledge(srv.knowledge_index)
    srv.save_experience_index(srv.experience_index)
    srv.save_importance(srv.importance_index)
    for path in (os.environ["MEMORY_PATH"], os.environ["EXPERIENCE_PATH"]):
        Path(path).unlink(missing_ok=True)


knowledge = json.loads((ROOT / "hermes_knowledge.json").read_text(encoding="utf-8"))
rng = random.Random(17)
base_items = rng.sample(list(knowledge.items()), 60)
base = dict(base_items)
weights = [1.0 / (index + 1) ** 1.1 for index in range(len(base_items))]
rng.shuffle(weights)
query_items = [item for item, _ in sorted(zip(base_items, weights), key=lambda pair: pair[1], reverse=True)]
query_weights = sorted(weights, reverse=True)
sequence = rng.choices(query_items, weights=query_weights, k=180)
expected_hot = [topic for topic, _ in query_items[:10]]

original_reconsolidate_text = srv.reconsolidate_text

def run(seeding, importance_max):
    reset(base)
    srv.IMPORTANCE_SEEDING = seeding
    srv.IMPORTANCE_MAX = importance_max
    writes = [0]
    def counting_reconsolidate(text, importance=0.0):
        changed = original_reconsolidate_text(text, importance)
        writes[0] += 1 if changed else 0
        return changed
    srv.reconsolidate_text = counting_reconsolidate
    hits = exact = 0
    latencies = []
    hot_hits = hot_total = 0
    for topic, aspects in sequence:
        canonical_ids = srv.encode(srv.canonical_fact_text(topic, aspects))
        present = cache_has_canonical(canonical_ids)
        actual, latency = post(f"{topic}について教えて")
        expected = "と".join(aspects) + "です。"
        hits += 1 if present else 0
        exact += 1 if actual == expected else 0
        latencies.append(latency)
        if topic in expected_hot:
            hot_total += 1
            hot_hits += 1 if present else 0
    srv.reconsolidate_text = original_reconsolidate_text
    latencies.sort()
    hotness = {topic: int(sequence.count((topic, aspects))) for topic, aspects in query_items[:10]}
    top_importance = sorted((srv.decayed_importance_score(key), key) for key in srv.importance_index if key.startswith("fact:"))[-10:]
    return {
        "seeding": seeding,
        "importance_max": importance_max,
        "queries": len(sequence),
        "cache_hits": hits,
        "cache_hit_rate": round(hits / len(sequence), 4),
        "hot10_hits": hot_hits,
        "hot10_total": hot_total,
        "hot10_hit_rate": round(hot_hits / max(hot_total, 1), 4),
        "reconsolidation_writes": writes[0],
        "exact": exact,
        "latency_median_s": round(latencies[len(latencies) // 2], 4),
        "hotness_top10": hotness,
        "top_importance": [{"score": round(score, 3), "key": key} for score, key in reversed(top_importance)],
    }


configs = [
    (False, 8.0),
    (True, 2.0),
    (True, 4.0),
    (True, 8.0),
]
out = {
    "cap": int(os.environ["MAX_COPY_ENTRIES"]),
    "topics": len(base),
    "zipf_exponent": 1.1,
    "results": [run(seeding, importance_max) for seeding, importance_max in configs],
}
server.shutdown()
server.server_close()
RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False))
