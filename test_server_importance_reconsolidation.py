# end-to-end importance metadata reseeding test
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_importance_reconsolidation.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_importance_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_importance_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_importance_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_importance_experience_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_importance_experience.jsonl")
os.environ["MAX_COPY_ENTRIES"] = os.environ.get("TEST_MAX_COPY_ENTRIES", "90")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv
from ingest_wiki_facts import parse_topics

topics = list(parse_topics(13).items())
important_topic = "日本語"
important_value = "かつての日本領だった国"
fillers = [(topic, aspects) for topic, aspects in topics if topic != important_topic]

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


def write_fillers(items):
    for topic, aspects in items:
        post(f"{topic}は{'と'.join(aspects)}です。")
        post(f"{topic}とは？")


def run(seeding):
    reset()
    srv.IMPORTANCE_SEEDING = seeding
    post(f"{important_topic}は{important_value}です。")
    post(f"{important_topic}とは？")
    write_fillers(fillers[:6])
    canonical = srv.encode(srv.canonical_fact_text(important_topic, [important_value]))
    first_present, first_access = cache_access(canonical)
    post(f"{important_topic}とは？")
    write_fillers(fillers[6:12])
    present, access = cache_access(canonical)
    actual = post(f"{important_topic}とは？")
    return {
        "seeding": seeding,
        "first_present": first_present,
        "first_access": first_access,
        "present_after_second_wave": present,
        "access_after_second_wave": access,
        "importance": srv.importance_value("fact:" + important_topic),
        "actual": actual,
        "exact": actual == important_value + "です。",
    }


def run_rewrite(seeding):
    reset()
    srv.IMPORTANCE_SEEDING = seeding
    post(f"{important_topic}は{important_value}です。")
    post(f"{important_topic}とは？")
    srv.bump_importance("fact:" + important_topic)
    write_fillers(fillers[:6])
    original = srv.encode(srv.canonical_fact_text(important_topic, [important_value]))
    pre_present, _ = cache_access(original)
    post(f"いや、{important_topic}は日本で使われる言語です。")
    corrected = srv.encode(srv.canonical_fact_text(important_topic, ["日本で使われる言語"]))
    rewrite_present, rewrite_access = cache_access(corrected)
    return {
        "seeding": seeding,
        "pre_rewrite_present": pre_present,
        "rewrite_present": rewrite_present,
        "rewrite_access": rewrite_access,
        "importance": srv.importance_value("fact:" + important_topic),
    }


def run_personal_rewrite():
    reset()
    srv.IMPORTANCE_SEEDING = True
    post("好きな食べ物はすしです。")
    post("好きな食べ物は？")
    srv.bump_importance("fact:user:食べ物")
    post("いや、好きな食べ物は刺身です。")
    corrected = srv.encode(srv.canonical_fact_text("user:食べ物", ["刺身"]))
    rewrite_present, rewrite_access = cache_access(corrected)
    return {
        "rewrite_present": rewrite_present,
        "rewrite_access": rewrite_access,
        "importance": srv.importance_value("fact:user:食べ物"),
        "index_ok": srv.knowledge_index.get("user:食べ物") == ["刺身"],
    }


results = [run(False), run(True)]
rewrite_results = [run_rewrite(False), run_rewrite(True)]
personal_rewrite_result = run_personal_rewrite()
server.shutdown()
server.server_close()
payload = {"cap": int(os.environ["MAX_COPY_ENTRIES"]), "results": results, "rewrite_results": rewrite_results, "personal_rewrite_result": personal_rewrite_result}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(payload, ensure_ascii=False))
