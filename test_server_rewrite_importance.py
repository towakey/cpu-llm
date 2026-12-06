# server-side rewrite importance test: corrected facts stay in working memory under one-shot crowding
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_rewrite_importance.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_rewrite_importance_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_rewrite_importance_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_rewrite_importance_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_rewrite_importance_experience.jsonl")
os.environ["MAX_COPY_ENTRIES"] = os.environ.get("TEST_MAX_COPY_ENTRIES", "90")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv
from ingest_wiki_facts import parse_topics

topics = list(parse_topics(13).items())
rewrite_topic = "日本語"
fillers = [(topic, aspects) for topic, aspects in topics if topic != rewrite_topic][:6]

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]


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
    srv.importance_index.clear()
    srv.save_knowledge(srv.knowledge_index)
    srv.save_importance(srv.importance_index)
    if Path(os.environ["MEMORY_PATH"]).exists():
        Path(os.environ["MEMORY_PATH"]).unlink()


def set_rewrite_boost(value):
    for block in srv.model.blocks:
        if hasattr(block, "copy_rewrite_boost"):
            block.copy_rewrite_boost = value


def run(boost):
    reset()
    set_rewrite_boost(boost)
    post(f"{rewrite_topic}はかつての日本領だった国です。")
    post(f"いや、{rewrite_topic}は日本で使われる言語です。")
    for topic, aspects in fillers:
        post(f"{topic}は{'と'.join(aspects)}です。")
        post(f"{topic}とは？")
    canonical = srv.encode(srv.canonical_fact_text(rewrite_topic, ["日本で使われる言語"]))
    present_before_query = srv.cache_has_tokens(srv.memory_state, canonical)
    canonical_access = 0.0
    if srv.memory_state and present_before_query:
        cache_ids = srv.memory_state[0][1][3][0].tolist()
        access = srv.memory_state[0][1][4][0]
        for needle in (canonical, canonical[1:]):
            size = len(needle)
            positions = [index for index in range(len(cache_ids) - size + 1) if cache_ids[index:index + size] == needle]
            if positions:
                canonical_access = float(access[positions[0]:positions[0] + size].max().item())
                break
    actual = post(f"{rewrite_topic}とは？")
    return {
        "rewrite_boost": boost,
        "present_before_query": present_before_query,
        "canonical_access": canonical_access,
        "expected": "日本で使われる言語です。",
        "actual": actual,
        "exact": actual == "日本で使われる言語です。",
        "entries": int(srv.memory_state[0][1][2].shape[1]) if srv.memory_state else 0,
    }


results = [run(0.0), run(1.0)]
server.shutdown()
server.server_close()
payload = {"cap": int(os.environ["MAX_COPY_ENTRIES"]), "results": results}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({str(row["rewrite_boost"]): [row["present_before_query"], row["canonical_access"], row["exact"], row["entries"], row["actual"]] for row in results}, ensure_ascii=False))
