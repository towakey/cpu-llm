# controlled repro of context-echo wrong episode lock-in (research-log #94):
# a successful QA pair for fact A in conversation context breaks retrieval for fact B
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_context_echo.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_echo_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_echo_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_echo_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_echo_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_echo_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]

def post(content_or_messages):
    if isinstance(content_or_messages, str):
        messages = [{"role": "user", "content": content_or_messages}]
    else:
        messages = content_or_messages
    body = json.dumps({"messages": messages, "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]

# setup: cat fact (2 aspects) then dog fact
post("猫は小型の哺乳類です")
post("猫は夜行性です")
post("犬は哺乳類です")

# baseline: isolated queries must be correct
dog_solo = post("犬について教えて")
cat_solo = post("猫について教えて")
cat_expected = cat_solo  # whatever the correct cat answer is, reuse as echo content

U, A = "user", "assistant"
echo_pair = [{"role": U, "content": "猫について教えて"}, {"role": A, "content": cat_expected}]
echo_query_only = [{"role": U, "content": "猫について教えて"}]
echo_answer_only = [{"role": A, "content": cat_expected}]

dog_after_pair = post(echo_pair + [{"role": U, "content": "犬について教えて"}])
dog_after_query_only = post(echo_query_only + [{"role": U, "content": "犬について教えて"}])
dog_after_answer_only = post(echo_answer_only + [{"role": U, "content": "犬について教えて"}])
# same-topic echo should stay correct (sanity: echo of cat then cat query)
cat_after_pair = post(echo_pair + [{"role": U, "content": "猫について教えて"}])
# multi-turn: two echo pairs then dog query
echo2 = echo_pair + [{"role": U, "content": "猫は何科？"}, {"role": A, "content": "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"}]
dog_after_full = post(echo2 + [{"role": U, "content": "犬について教えて"}])

server.shutdown()
server.server_close()
result = {
    "dog_solo": dog_solo,
    "dog_solo_ok": dog_solo == "哺乳類です。",
    "cat_solo": cat_solo,
    "dog_after_pair": dog_after_pair,
    "dog_after_pair_ok": dog_after_pair == "哺乳類です。",
    "dog_after_query_only": dog_after_query_only,
    "dog_after_query_only_ok": dog_after_query_only == "哺乳類です。",
    "dog_after_answer_only": dog_after_answer_only,
    "dog_after_answer_only_ok": dog_after_answer_only == "哺乳類です。",
    "cat_after_pair": cat_after_pair,
    "cat_after_pair_ok": cat_after_pair == cat_expected,
    "dog_after_full": dog_after_full,
    "dog_after_full_ok": dog_after_full == "哺乳類です。",
}
RESULT.parent.mkdir(exist_ok=True)
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
