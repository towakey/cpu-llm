#!C:/Users/Administrator/repos/nanoGPT/.venv/Scripts/python.exe
# -*- coding: utf-8 -*-
# NOTE: shebang must point at a Python with torch installed; edit for your machine.
"""Pure-CGI version: loads the model per request, no persistent backend needed.
For shared hosting (sakura rental server etc.) where background processes are killed.
Memory persists across requests via hermes_fast_memory.pt.

shortcut: concurrent requests can lose memory writes (last-writer-wins on the
memory file); upgrade by serializing with a lockfile when traffic grows.
"""
import json
import os
import sys
import time
import uuid

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_DIR)


def emit(obj):
    body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    sys.stdout.buffer.write(b"Content-Type: application/json; charset=utf-8\r\n\r\n" + body)


def main():
    if os.environ.get("REQUEST_METHOD", "GET") != "POST":
        emit({"object": "list", "data": [{"id": "tiny-titans-cpu", "object": "model", "created": 0, "owned_by": "local"}]})
        return
    try:
        length = int(os.environ.get("CONTENT_LENGTH") or 0)
        request = json.loads(sys.stdin.buffer.read(length) or b"{}")
        import memory_server as ms

        messages = request.get("messages", [])
        prompt = ms.messages_to_prompt(messages)
        max_tokens = min(int(request.get("max_tokens", 120)), 512)
        temperature = float(request.get("temperature", 0.8))
        text, prompt_tokens, completion_tokens = ms.generate(prompt, max_tokens, temperature, ms.latest_user_memory_text(messages))
        emit({
            "id": "chatcmpl-" + uuid.uuid4().hex,
            "object": "chat.completion",
            "created": int(time.time()),
            "model": request.get("model", "tiny-titans-cpu"),
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "length"}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "total_tokens": prompt_tokens + completion_tokens},
        })
    except Exception as exc:
        emit({"error": {"message": str(exc), "type": "server_error"}})


if __name__ == "__main__":
    main()
