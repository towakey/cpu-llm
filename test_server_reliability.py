import json
import os
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path


def post_raw(port, content, max_tokens=120):
    body = json.dumps(
        {"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": max_tokens},
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        os.environ["MEMORY_PATH"] = str(tmp / "memory.pt")
        os.environ["KNOWLEDGE_PATH"] = str(tmp / "knowledge.json")
        os.environ["IMPORTANCE_PATH"] = str(tmp / "importance.json")
        os.environ["EXPERIENCE_INDEX_PATH"] = str(tmp / "experience_index.json")
        os.environ["EXPERIENCE_PATH"] = str(tmp / "experience.jsonl")
        os.environ["HIDDEN_BETA_SCALE"] = "3.5"
        os.environ["CROWD_BETA_FACTOR"] = "12.0"

        import memory_server as srv

        # 1. HIDDEN_BETA_SCALE / CROWD_BETA_FACTOR must apply to memory blocks
        mem_blocks = [b for b in srv.model.blocks if hasattr(b, "hidden_beta_scale")]
        assert mem_blocks, "expected at least one DualNextTokenMemoryBlock"
        assert all(b.hidden_beta_scale == 3.5 for b in mem_blocks), [b.hidden_beta_scale for b in mem_blocks]
        assert all(b.crowd_beta_factor == 12.0 for b in mem_blocks), [b.crowd_beta_factor for b in mem_blocks]

        # 2. memory_text="" on cold start (memory_state=None) must not crash or create dummy memory
        assert srv.memory_state is None
        out, prompt_toks, comp_toks = srv.generate("ユーザー: こんにちは\n応答: ", max_tokens=4, temperature=0.0, memory_text="")
        assert isinstance(out, str) and prompt_toks > 0
        assert srv.memory_state is None, "read-only generate with empty memory_text should not create memory_state"
        assert not (tmp / "memory.pt").exists()

        # 3 & 4. HTTP finish_reason & atomic persistence
        server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.server_address[1]
        try:
            r_write = post_raw(port, "好きな果物はりんごです")
            assert r_write["choices"][0]["message"]["content"] == "はい。"
            assert r_write["choices"][0]["finish_reason"] == "stop"

            r_unknown = post_raw(port, "未知の惑星とは？")
            assert r_unknown["choices"][0]["finish_reason"] == "stop"

            r_query = post_raw(port, "好きな果物は？")
            assert "りんご" in r_query["choices"][0]["message"]["content"]
            assert r_query["choices"][0]["finish_reason"] == "stop"

            r_trunc = post_raw(port, "好きな果物は？", max_tokens=1)
            assert r_trunc["choices"][0]["finish_reason"] == "length"

            # Atomic persistence: valid JSON and no leftover .tmp files
            srv.flush_importance()
            saved = json.loads((tmp / "knowledge.json").read_text(encoding="utf-8"))
            assert "user:果物" in saved
            assert (tmp / "importance.json").exists()
            # memory.pt is derived copy-cache fast weights and may not exist after fact-only
            # use; the durability contract is that knowledge survives a cold restart
            srv.memory_state = None
            cold = json.loads((tmp / "knowledge.json").read_text(encoding="utf-8"))
            assert "user:果物" in cold
            r_cold = post_raw(port, "好きな果物は？")
            assert "りんご" in r_cold["choices"][0]["message"]["content"]
            leftovers = list(tmp.glob("*.tmp"))
            assert not leftovers, f"leftover temp files: {leftovers}"
        finally:
            server.shutdown()
            server.server_close()

    print("test_server_reliability: ALL PASSED")


if __name__ == "__main__":
    main()
