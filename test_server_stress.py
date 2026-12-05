# end-to-end server stress: long mixed conversation through the CGI endpoint
import json
import urllib.request

URL = "http://127.0.0.1/llm/memory_chat.py"


def chat(messages):
    req = urllib.request.Request(
        URL,
        data=json.dumps({"model": "tiny-titans-cpu", "messages": messages, "temperature": 0}).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    return json.loads(urllib.request.urlopen(req, timeout=90).read())["choices"][0]["message"]["content"]


NOISE = ["こんにちは", "おはよう", "元気ですか", "ありがとう", "名前は"]
FACTS = [
    ("好きな食べ物は寿司です。", "好きな食べ物は？", "寿司です。"),
    ("東京は日本の首都です。", "東京とは？", "日本の首都です。"),
    ("好きな動物はねこです。", "好きな動物は？", "ねこです。"),
    ("富士山は日本一高い山です。", "富士山とは？", "日本一高い山です。"),
    ("好きな色は青です。", "好きな色は？", "青です。"),
]

conv = []
results = []
# write 5 facts with noise in between
for i, (write, _, _) in enumerate(FACTS):
    conv.append({"role": "user", "content": write})
    ack = chat(conv)
    conv.append({"role": "assistant", "content": ack})
    results.append(("ack{0}".format(i), ack == "はい。", ack))
    noise = NOISE[i % len(NOISE)]
    conv.append({"role": "user", "content": noise})
    nres = chat(conv)
    conv.append({"role": "assistant", "content": nres})

# recall all 5 after the full history
for i, (_, query, expected) in enumerate(FACTS):
    conv.append({"role": "user", "content": query})
    out = chat(conv)
    conv.append({"role": "assistant", "content": out})
    results.append(("recall{0}".format(i), expected in out, out))

ok = sum(1 for _, hit, _ in results if hit)
print("server stress:", ok, "/", len(results))
for name, hit, out in results:
    print(("OK " if hit else "NG "), name, "->", repr(out[:30]))
print("turns:", len(conv))
