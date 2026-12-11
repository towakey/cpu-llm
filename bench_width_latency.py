# width-scaled checkpoint CPU latency bench: write/query wall time per operation
import sys, os, json, tempfile, threading, time, urllib.request
sys.path.insert(0, '.')
tmp = tempfile.mkdtemp()
os.environ["MEMORY_PATH"] = tmp + "/memory.pt"
os.environ["KNOWLEDGE_PATH"] = tmp + "/knowledge.json"
os.environ["EXPERIENCE_PATH"] = tmp + "/experience.jsonl"
os.environ["EXPERIENCE_INDEX_PATH"] = tmp + "/index.json"
os.environ["IMPORTANCE_PATH"] = tmp + "/importance.json"
t0 = time.time()
import memory_server as srv
print(f"model load: {time.time()-t0:.1f}s params: {sum(p.numel() for p in srv.model.parameters())}")
from http.server import ThreadingHTTPServer
server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
def post(c):
    body = json.dumps({"messages":[{"role":"user","content":c}],"temperature":0.0,"max_tokens":80}, ensure_ascii=False).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    t = time.time()
    r = json.loads(urllib.request.urlopen(req, timeout=120).read())["choices"][0]["message"]["content"]
    return r, time.time() - t
post("日本の首都は東京です")  # warmup
srv.memory_state = None
writes = []
for i, c in enumerate(["昨日映画を見た", "一昨日ラーメンを食べた", "先週歯医者に行った"]):
    _, dt = post(c)
    writes.append(dt)
    srv.memory_state = None
queries = []
for c in ["映画を見たっけ？", "昨日何した？", "日本の首都は？"]:
    _, dt = post(c)
    queries.append(dt)
    srv.memory_state = None
print(f"write latency: {[f'{x*1000:.0f}' for x in writes]}ms avg {sum(writes)/len(writes)*1000:.0f}ms")
print(f"query latency: {[f'{x*1000:.0f}' for x in queries]}ms avg {sum(queries)/len(queries)*1000:.0f}ms")
print("sample write check:", post("映画を見たっけ？")[0])
server.shutdown()
