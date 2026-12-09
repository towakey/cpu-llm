# end-to-end event correction test: negative correction deletes the matching persistent event
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_correction.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_correction_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_correction_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_correction_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_correction_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_correction_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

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


post("昨日映画を見ました")
post("今日映画を見ました")
before = post("映画の経験は？")
post("いや、昨日映画を見ていません")
expected = "今日映画を見ました。"
actual = post("映画の経験は？")
srv.memory_state = None
after_evict = post("映画の経験は？")
time_unknown = post("昨日何をした？")
post("今日音楽を聞いた")
post("映画の経験は？")
post("いや、最後のは嘘")
bare_unknown = post("映画の経験は？")
post("昨日母と舞台を見た")
polite_negative_correction_ack = post("いや、昨日母と舞台を見ませんでした")
srv.memory_state = None
polite_negative_correction_query = post("舞台の経験は？")
server.shutdown()
server.server_close()
result = {
    "before": before,
    "expected": expected,
    "actual": actual,
    "exact": actual == expected,
    "after_evict_exact": after_evict == expected,
    "time_unknown_ok": time_unknown == "昨日の経験はまだ覚えていません。",
    "bare_unknown_ok": bare_unknown == "映画の経験はまだ覚えていません。",
    "bare_delete_ok": "映画" not in srv.experience_index,
    "music_ok": srv.experience_index.get("音楽") == ["今日音楽を聞いた"],
    "polite_negative_correction_ack": polite_negative_correction_ack == "はい。",
    "polite_negative_correction_exact": polite_negative_correction_query == "舞台の経験はまだ覚えていません。",
    "polite_negative_correction_query_actual": polite_negative_correction_query,
    "polite_negative_delete_ok": "舞台" not in srv.experience_index,
    "delete_ok": "今日映画を見ました" not in srv.experience_index.get("__order__", []),
    "order_ok": "昨日映画を見ました" not in srv.experience_index.get("__order__", []),
    "count_ok": "昨日映画を見ました" not in srv.experience_index.get("__counts__", {}),
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
