#!C:/Users/Administrator/repos/nanoGPT/.venv/Scripts/python.exe
# -*- coding: utf-8 -*-
# NOTE: the shebang above must point at a Python with torch installed; edit for your machine.
"""CGI bridge for XAMPP/Apache: forwards OpenAI-style requests to the persistent
memory_server backend, starting it in the background if it is not running.

shortcut: backend is spawned detached and outlives Apache requests; on shared
hosting that kills background processes, upgrade to a per-request model loader.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = "http://127.0.0.1:8000"
LOCK_DIR = os.path.join(REPO_DIR, "cgi-bin")


def backend_alive():
    try:
        urllib.request.urlopen(BACKEND + "/v1/models", timeout=2)
        return True
    except Exception:
        return False


def start_backend():
    log = open(os.path.join(LOCK_DIR, "backend.log"), "ab")
    kwargs = {"cwd": REPO_DIR, "stdout": log, "stderr": log, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([sys.executable, "memory_server.py"], **kwargs)


def respond(status, body):
    print("Content-Type: application/json; charset=utf-8")
    print("Access-Control-Allow-Origin: *")
    print()
    sys.stdout.flush()
    data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
    sys.stdout.buffer.write(data)


def main():
    method = os.environ.get("REQUEST_METHOD", "GET")
    if method == "OPTIONS":
        print("Access-Control-Allow-Origin: *")
        print("Access-Control-Allow-Headers: Content-Type, Authorization")
        print("Content-Type: text/plain")
        print()
        return

    if not backend_alive():
        start_backend()
        deadline = time.time() + 60
        while time.time() < deadline and not backend_alive():
            time.sleep(0.5)
    if not backend_alive():
        respond(502, {"error": {"message": "backend failed to start", "type": "backend_error"}})
        return

    length = int(os.environ.get("CONTENT_LENGTH") or 0)
    payload = sys.stdin.buffer.read(length) if length else None
    path = "/v1/chat/completions" if method == "POST" else "/v1/models"
    req = urllib.request.Request(
        BACKEND + path,
        data=payload,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            respond(200, resp.read())
    except urllib.error.HTTPError as exc:
        respond(exc.code, exc.read())
    except Exception as exc:
        respond(502, {"error": {"message": str(exc), "type": "backend_error"}})


if __name__ == "__main__":
    main()
