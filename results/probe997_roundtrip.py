import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH", "KNOWLEDGE_PATH", "IMPORTANCE_PATH", "EXPERIENCE_INDEX_PATH", "EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT / "results" / ("probe997round_" + name.lower()))
    Path(os.environ[name]).unlink(missing_ok=True)
sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]

def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            return json.loads(response.read().decode())["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        return "HTTP" + str(e.code) + ":" + e.read().decode()

def show(text):
    print(text, "=>", post(text))
    print(" index", {k: v for k, v in srv.experience_index.items() if not k.startswith("__")})

show("明日乾物屋に行ってくる")
show("乾物屋に行ってくる？")
show("明日乾物屋に行ってくる？")
show("明日の予定は？")
show("乾物屋の経験は？")
show("明日乾物屋に行ってきます")
show("乾物屋の経験は？")
show("やっぱり明日乾物屋に行かない")
show("乾物屋の経験は？")
show("明日乾物屋に行ってくる")
show("明日乾物屋に行ってきた")
show("明日の予定は？")
show("乾物屋の経験は？")
