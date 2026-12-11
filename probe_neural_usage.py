"""Measure how much of production conversation actually uses the neural forward pass.

Issue #5 claims deterministic bypasses dominate. This probe instruments the generation
paths and runs a natural conversation through the real HTTP handler, counting:
- direct_chain_episode/full bypasses (no neural compute at all)
- direct_chain_token steps (replay without forward)
- neural forward steps (ONNX driver or eager)
- handler-level replies that never call generate with content generation
"""
import json
import os
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

_tmp = Path(tempfile.mkdtemp())
os.environ["MEMORY_PATH"] = str(_tmp / "memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(_tmp / "knowledge.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(_tmp / "index.json")
os.environ["IMPORTANCE_PATH"] = str(_tmp / "importance.json")
os.environ["EXPERIENCE_PATH"] = str(_tmp / "exp.jsonl")
os.environ["ONNX_INFERENCE"] = "1"

import memory_server as srv

counters = {
    "generate_calls": 0,
    "neural_forward_steps": 0,
    "chain_token_steps": 0,
    "chain_episode_bypass": 0,
    "generated_tokens": 0,
}

orig_generate = srv.generate


def counting_generate(*args, **kwargs):
    counters["generate_calls"] += 1
    out = orig_generate(*args, **kwargs)
    counters["generated_tokens"] += out[2]
    return out


srv.generate = counting_generate

# instrument the driver and eager paths
import onnx_inference

orig_driver_step = onnx_inference.OnnxCopyDriver.forward_step


def counting_driver_step(self, *args, **kwargs):
    counters["neural_forward_steps"] += 1
    return orig_driver_step(self, *args, **kwargs)


onnx_inference.OnnxCopyDriver.forward_step = counting_driver_step

chain_block = next((b for b in srv.model.blocks if hasattr(b, "direct_chain_token")), None)
orig_chain_token = chain_block.direct_chain_token
orig_chain_episode = chain_block.direct_chain_episode


def counting_chain_token(mem_c):
    result = orig_chain_token(mem_c)
    if result is not None:
        counters["chain_token_steps"] += 1
    return result


def counting_chain_episode(mem_c, max_tokens, eos):
    result = orig_chain_episode(mem_c, max_tokens, eos)
    if result is not None:
        counters["chain_episode_bypass"] += 1
    return result


chain_block.direct_chain_token = counting_chain_token
chain_block.direct_chain_episode = counting_chain_episode

orig_update_memory = srv.update_memory
counters["write_forward_passes"] = 0


def counting_update_memory(*args, **kwargs):
    counters["write_forward_passes"] += 1
    return orig_update_memory(*args, **kwargs)


srv.update_memory = counting_update_memory

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]


def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())["choices"][0]["message"]["content"]


conversation = [
    "好きな果物はりんごです",
    "好きな果物は？",
    "昨日映画を見た",
    "映画の経験は？",
    "今日寿司を食べた",
    "いや、今日寿司を食べなかった",
    "寿司の経験は？",
    "明日歯医者に行く予定です",
    "明日の予定を教えて",
    "ピカチュウとは？",
    "未知の惑星とは？",
    "こんにちは",
    "今日の気分は？",
    "好きな色は青です",
    "好きな色は？",
    "先週末何をした？",
]

snapshots = []
for utterance in conversation:
    before = dict(counters)
    reply = post(utterance)
    delta = {key: counters[key] - before[key] for key in counters}
    snapshots.append({"utterance": utterance, "reply": reply[:40], **delta})

server.shutdown()
server.server_close()

total_neural = counters["neural_forward_steps"]
total_chain = counters["chain_token_steps"]
result = {
    "per_utterance": snapshots,
    "totals": counters,
    "neural_steps_per_utterance": total_neural / len(conversation),
    "chain_steps_per_utterance": total_chain / len(conversation),
    "chain_episode_bypasses": counters["chain_episode_bypass"],
}
out = Path("results/neural_usage_probe.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=1))
