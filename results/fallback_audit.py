"""neural fallback audit harness (issue #12): drive memory-domain queries e2e and count
how many fall through to neural generation. memory-domain queries should resolve through
deterministic echo/denial/honest-unknown machinery — nonzero fallback count signals a
coverage regression or an unrouted frame."""
import sys, os, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
for name in ("MEMORY_PATH", "KNOWLEDGE_PATH", "IMPORTANCE_PATH", "EXPERIENCE_INDEX_PATH", "EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT / "results" / ("fbaudit_" + name.lower()))
sys.path.insert(0, str(ROOT))
# fresh memory each run — stale state would make query outcomes history-dependent
for name in ("MEMORY_PATH", "KNOWLEDGE_PATH", "IMPORTANCE_PATH", "EXPERIENCE_INDEX_PATH", "EXPERIENCE_PATH"):
    p = Path(os.environ[name])
    if p.exists():
        p.unlink()
import memory_server as srv
from http.server import ThreadingHTTPServer
import threading, urllib.request

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]

def post(text):
    body = json.dumps({"messages": [{"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())["choices"][0]["message"]["content"]

MEMORY_DOMAIN_CORPUS = [
    # writes across frames
    "昨日映画を見た", "昨日母と泳いだ", "明日映画を見る予定", "毎日泳いでる",
    "12月25日にケーキを食べた", "去年のクリスマスにケーキを食べた", "先週図書館に行った",
    "昨日2時間走った", "昨日ゆっくり泳いだ", "正月に実家に帰る予定",
    # yes/no verification
    "映画見た？", "泳いだ？", "昨日映画見た？", "ケーキ食べた？", "走った？",
    # negative / cancellation
    "昨日泳がなかった", "やっぱり映画見ない", "いや、見なかった",
    # correction
    "いや、ドラマを見た", "いや、父と泳いだ", "いや、3時間走った",
    # wh queries
    "昨日何した？", "何を見た？", "いつ映画見た？", "どこに行った？", "誰と泳いだ？",
    # inventory / recall
    "映画の経験は？", "何か予定ある？", "12月に何した？", "今年何した？",
    # when / countdown / experiential
    "映画を見るのはいつ？", "クリスマスまであと何日？", "泳いだことある？",
    # unknown memory denial (must stay deterministic honest denial)
    "将棋した？", "ピアノの経験は？", "昨日カレー食べた？",
]
results = []
fallback_hits = []
for line in MEMORY_DOMAIN_CORPUS:
    before = srv.NEURAL_FALLBACK_COUNT
    reply = post(line)
    after = srv.NEURAL_FALLBACK_COUNT
    hit = after - before
    results.append({"input": line, "reply": reply[:60], "fallback": hit})
    if hit:
        fallback_hits.append(line)

out = {
    "total": len(MEMORY_DOMAIN_CORPUS),
    "fallback_count": sum(r["fallback"] for r in results),
    "fallback_inputs": fallback_hits,
    "detail": results,
}
(ROOT / "results" / "fallback_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("fallback_audit_json_written")
server.shutdown()
