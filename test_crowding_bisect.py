# bisect: do personal-fact retrieval failures reproduce WITHOUT wiki interleaving/noise?
# pure condition writes 20 facts then recalls; isolates crowding-vs-interleaving (research-log #102)
import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
ROOT = Path(__file__).parent
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "bisect_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "bisect_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "bisect_importance.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "bisect_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "bisect_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for p in list(os.environ.values()):
    if isinstance(p, str) and "bisect" in p:
        Path(p).unlink(missing_ok=True)
sys.path.insert(0, str(ROOT))
import memory_server as srv
server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]
history = []
def chat(content):
    history.append({"role": "user", "content": content})
    body = json.dumps({"messages": list(history), "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        ans = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    history.append({"role": "assistant", "content": ans})
    return ans
FACTS = [("食べ物","寿司"),("色","青"),("動物","猫"),("映画","千と千尋"),("音楽","ジャズ"),("本","ノルウェイの森"),("季節","秋"),("飲み物","コーヒー"),("スポーツ","テニス"),("都市","京都")]
for kind, value in FACTS:
    chat(f"好きな{kind}は{value}です")
fails = 0
for kind, value in FACTS:
    actual = chat(f"好きな{kind}は？")
    ok = actual == f"{value}です。"
    if not ok:
        fails += 1
        print("FAIL", kind, "exp:", value, "got:", repr(actual[:24]))
print(f"pure personal-only recall: {10-fails}/10")
server.shutdown(); server.server_close()
