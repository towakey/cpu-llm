# hard-negative copy test: facts whose values share prefixes must not cross-contaminate
# (n-gram copy keys structurally collide on shared prefixes, see research-log #22)
import json
import urllib.request

PAIRS = [
    # (kind1, value1, kind2, value2) — values share a 2+ char prefix
    ("東京", "日本の首都", "富士山", "日本一高い山"),
    ("あいう", "さくらんぼ", "かきく", "さくらもち"),
    ("abc", "ねこみみ", "xyz", "ねこまんま"),
]


def chat(messages):
    req = urllib.request.Request(
        "http://127.0.0.1/llm/memory_chat.py",
        data=json.dumps({"model": "tiny-titans-cpu", "messages": messages, "temperature": 0}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return json.loads(urllib.request.urlopen(req, timeout=90).read())["choices"][0]["message"]["content"]


passed = 0
total = 0
for k1, v1, k2, v2 in PAIRS:
    conv = [{"role": "user", "content": f"{k1}は{v1}です。"}]
    chat(conv)
    conv = [{"role": "user", "content": f"{k2}は{v2}です。"}]
    chat(conv)
    # noise
    chat([{"role": "user", "content": "こんにちは"}])
    for kind, value in ((k1, v1), (k2, v2)):
        total += 1
        answer = chat([{"role": "user", "content": f"{kind}とは？"}])
        ok = answer == f"{value}です。"
        passed += ok
        print(("OK " if ok else "NG ") + f"{kind} -> '{answer}' (expect '{value}です。')")
print(f"hardnegative: {passed} / {total}")
