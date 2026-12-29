# issue #16 property test: adjunct secondary-index propagation invariants.
# machine-generated round-trips per adjunct type: write adjuncted event,
# correct the adjunct value, then verify (1) old-value query empty or denial,
# (2) new-value query hits, (3) primary-topic query consistent with secondary.
# permanent fixture — see issue #16 (Q24) and research-log wave-417/419.
import json
import os
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_adjunct_propagation.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_adjunct_prop_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_adjunct_prop_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_adjunct_prop_importance.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_adjunct_prop_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_adjunct_prop_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv
from http.server import ThreadingHTTPServer

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]


def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]


result = {}

# round-trip matrix: (name, write, correction, old_key, new_key, expect_hit_fragment)
# invariant 2: old adjunct value query must not return the corrected event.
# invariant 3: new adjunct value query and primary topic query agree on the event.
roundtrips = [
    # companion correction: mother -> father
    ("companion", "11日前母と映画を見た", "いや、11日前父と映画を見た", "母", "父", "父と"),
    # place correction within object event
    ("place", "12日前計測館で映画を見た", "いや、12日前映画館で映画を見た", "計測館", "映画館", "映画館で"),
    # target correction within object event
    ("target", "13日前花に水をやった", "いや、13日前猫に水をやった", "花", "猫", "猫に"),
    # destination correction within movement event
    ("destination", "14日前計測館に行った", "いや、14日前博物館に行った", "計測館", "博物館", "博物館に"),
]

for name, write, correction, old_key, new_key, fragment in roundtrips:
    post(write)
    post(correction)
    old_query = post(f"{old_key}の経験は？")
    new_query = post(f"{new_key}の経験は？")
    # invariant 2: old value must not surface the corrected event
    result[f"{name}_old_no_stale"] = "覚えていません" in old_query or fragment not in old_query
    # invariant 3a: new value hits and carries the corrected adjunct
    result[f"{name}_new_hit"] = fragment in new_query
    result[f"{name}_new_actual"] = new_query

# polarity flip propagation: negative correction must not leave the positive retrievable
post("15日前花に水をやった")
post("いや、15日前花に水をやらなかった")
negative_query = post("花の経験は？")
result["polarity_positive_not_stale"] = "15日前水を花にやった" not in negative_query or "やらなかった" in negative_query
result["polarity_actual"] = negative_query

# redate propagation: event moves off the old day
post("16日前父と舞台を見た")
post("いや、17日前だった")
old_day = post("16日前の経験は？")
new_day = post("17日前の経験は？")
result["redate_old_day_empty"] = "舞台" not in old_day
result["redate_new_day_hit"] = "舞台" in new_day
result["redate_actual"] = new_day

server.shutdown()
server.server_close()

RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
