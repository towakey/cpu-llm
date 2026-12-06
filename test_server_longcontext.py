# measure whether long noisy chat history interferes with memory recall over the real HTTP path
import json
import os
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_longcontext.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_longcontext_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_longcontext_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_longcontext_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_longcontext_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]

def post_messages(messages):
    body = json.dumps({"messages": messages, "temperature": 0.0, "max_tokens": 80}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"], time.perf_counter() - started

def post(content):
    return post_messages([{"role": "user", "content": content}])

post("映画は家族で見るものです。")
expected = "家族で見るものです。"
noise_texts = [
    "昨日は映画を見ました",
    "少し疲れました",
    "今週は忙しい感じがします",
    "あとで確認します",
]
rows = []
for noise_kind in ("repeated", "varied", "partial_topic", "decoy_statement"):
    for noise_pairs in (0, 5, 10, 20, 30):
        history = [{"role": "user", "content": "映画は家族で見るものです。"}, {"role": "assistant", "content": "はい"}]
        for index in range(noise_pairs):
            if noise_kind == "repeated":
                noise = "こんにちは"
            elif noise_kind == "partial_topic" and index == noise_pairs - 1:
                noise = "映画は見ました"
            elif noise_kind == "decoy_statement" and index == noise_pairs - 1:
                noise = "映画は一人で見るものだった"
            else:
                noise = noise_texts[index % len(noise_texts)]
            history.extend([
                {"role": "user", "content": noise},
                {"role": "assistant", "content": "そうですね"},
            ])
        history.append({"role": "user", "content": "映画とは？"})
        actual, latency = post_messages(history)
        rows.append({
            "noise_kind": noise_kind,
            "noise_pairs": noise_pairs,
            "expected": expected,
            "actual": actual,
            "exact": actual == expected,
            "latency_s": round(latency, 4),
        })

server.shutdown()
server.server_close()
result = {"rows": rows, "exact_count": sum(row["exact"] for row in rows)}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
