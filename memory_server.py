import json
import os
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

import torch
import torch.nn.functional as F

import arch_compare as ac
from bpe_tokenizer import SimpleBPETokenizer
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM

ROOT = Path(__file__).parent
DEFAULT_BPE_CKPT = ROOT / "checkpoints" / "cpu_delta_japanese_bpe_seed1337.pt"
LEGACY_CKPT = ROOT / "checkpoints" / "japanese_instruction_adaptive_seed1337.pt"
CHECKPOINT_PATH = Path(
    os.environ.get("CHECKPOINT", str(DEFAULT_BPE_CKPT if DEFAULT_BPE_CKPT.exists() else LEGACY_CKPT))
)
MEMORY_PATH = Path(os.environ.get("MEMORY_PATH", str(ROOT / "hermes_fast_memory.pt")))
EXPERIENCE_PATH = Path(os.environ.get("EXPERIENCE_PATH", str(ROOT / "hermes_experience.jsonl")))
PORT = int(os.environ.get("PORT", "8000"))
CPU_THREADS = int(os.environ.get("CPU_THREADS", str(os.cpu_count() or 4)))
SURPRISE_ENV = os.environ.get("SURPRISE_THRESHOLD", "2.5")
SURPRISE_THRESHOLD = None if SURPRISE_ENV.lower() in ("none", "off", "") else float(SURPRISE_ENV)


class MemoryEngine:
    """Unified inference & persistent memory engine supporting both CPUDeltaLM (BPE) and legacy checkpoints."""

    def __init__(self, checkpoint_path: Path = CHECKPOINT_PATH, memory_path: Path = MEMORY_PATH):
        torch.set_num_threads(CPU_THREADS)
        self.checkpoint_path = Path(checkpoint_path)
        self.memory_path = Path(memory_path)
        self.lock = Lock()

        checkpoint = torch.load(self.checkpoint_path, map_location="cpu", weights_only=False)
        self.arch = checkpoint.get("arch", "legacy")
        self.meta = checkpoint.get("meta", {})

        if self.arch == "cpu_delta_lm":
            cfg = CPUDeltaConfig(**checkpoint["config"])
            self.model = CPUDeltaLM(cfg)
            self.block_size = cfg.block_size
            self.is_delta = True
        else:
            self.model = ac.TinyConvGqaNextMemory(
                self.meta["vocab_size"],
                memory_dim=checkpoint.get("memory_dim", 32),
                alpha_scale=checkpoint.get("alpha_scale", 0.001),
                theta_scale=checkpoint.get("theta_scale", 0.1),
                adaptive=checkpoint.get("adaptive", False),
            )
            self.block_size = ac.BLOCK_SIZE
            self.is_delta = False

        state = dict(checkpoint["model_state"])
        if "attn.q_proj.weight" in state:
            for key in list(state.keys()):
                if key.startswith("attn."):
                    state["attn.0." + key[len("attn."):]] = state.pop(key)
        self.model.load_state_dict(state, strict=False)
        self.model.eval()

        if "tokenizer" in checkpoint:
            self.tokenizer = SimpleBPETokenizer.from_dict(checkpoint["tokenizer"])
            self.eos_id = self.tokenizer.eos_id
        else:
            self.tokenizer = None
            self.stoi = self.meta["stoi"]
            self.itos = self.meta["itos"]
            self.eos_id = self.stoi.get(self.meta["eos"]) if self.meta.get("eos") else None

        self.memory_state = self._load_memory_state()

    def _load_memory_state(self):
        if not self.memory_path.exists():
            return None
        saved = torch.load(self.memory_path, map_location="cpu", weights_only=False)
        if saved.get("arch", "legacy") != self.arch:
            return None
        if self.is_delta:
            return (saved["memory"], None)
        return (saved["memory"], saved["momentum"])

    def _save_memory_state(self):
        if self.memory_state is None:
            return
        if self.is_delta:
            torch.save({"arch": self.arch, "memory": self.memory_state[0]}, self.memory_path)
        else:
            torch.save(
                {"arch": self.arch, "memory": self.memory_state[0], "momentum": self.memory_state[1]},
                self.memory_path,
            )

    def encode(self, text: str) -> list[int]:
        if self.tokenizer is not None:
            return self.tokenizer.encode(text) or [self.tokenizer.pad_id]
        fallback = self.stoi.get(" ", 0)
        return [self.stoi.get(ch, fallback) for ch in text] or [fallback]

    def decode(self, ids: list[int]) -> str:
        if self.tokenizer is not None:
            return self.tokenizer.decode(ids, skip_special=True)
        return "".join(self.itos[i] for i in ids)

    @torch.inference_mode()
    def _commit_legacy(self, ids: list[int], state):
        for start in range(0, len(ids), self.block_size):
            chunk = ids[start : start + self.block_size]
            x = torch.tensor([chunk], dtype=torch.long)
            _, state = self.model(x, memory_state=state, update_memory=True, return_memory_state=True)
        return (state[0].clone(), state[1].clone())

    @torch.inference_mode()
    def generate(self, prompt: str, max_tokens: int = 120, temperature: float = 0.0):
        prompt_ids = self.encode(prompt)
        with self.lock:
            if self.is_delta:
                # Memory-write mode during generation: writes are needed for computation
                # on a fresh state, but once facts are committed they overwrite same-key
                # fact memory during query prefill and destroy recall (echo degeneration).
                # Persistence is handled by commit_memory below either way.
                generated, finish_reason, _ = self.model.generate_cached(
                    prompt_ids,
                    max_new_tokens=max_tokens,
                    temperature=temperature,
                    eos_id=self.eos_id,
                    memory_state=self.memory_state,
                    update_memory=self.memory_state is None,
                )
                # Question turns are never committed: training only ever writes memory
                # during teach episodes, and committing queries/answers overwrites same-key
                # fact memory (observed: recall degenerates after one committed QA turn).
                last_user = ""
                for line in prompt.strip().splitlines():
                    if line.startswith("ユーザー: "):
                        last_user = line[len("ユーザー: "):].strip()
                is_question = (
                    last_user.endswith(("か", "か?", "か？", "?", "？"))
                    or "何ですか" in last_user
                    or "教えて" in last_user
                )
                if not is_question:
                    commit_ids = prompt_ids + generated + ([self.eos_id] if self.eos_id is not None else [])
                    new_state = self.model.commit_memory(
                        commit_ids,
                        memory_state=self.memory_state,
                        surprise_threshold=SURPRISE_THRESHOLD,
                    )
                    self.memory_state = (new_state[0].clone(), None)
            else:
                state = self.memory_state
                generated = []
                context = list(prompt_ids)
                finish_reason = "length"
                for _ in range(max_tokens):
                    x = torch.tensor([context[-self.block_size :]], dtype=torch.long)
                    logits = self.model(x, memory_state=state, update_memory=True)
                    last = logits[:, -1, :]
                    if temperature <= 1e-5:
                        next_id = int(torch.argmax(last, dim=-1).item())
                    else:
                        probs = F.softmax(last / temperature, dim=-1)
                        next_id = int(torch.multinomial(probs, num_samples=1).item())
                    if self.eos_id is not None and next_id == self.eos_id:
                        finish_reason = "stop"
                        break
                    generated.append(next_id)
                    context.append(next_id)
                self.memory_state = self._commit_legacy(prompt_ids + generated, state)

            self._save_memory_state()
        return self.decode(generated).strip(), len(prompt_ids), len(generated), finish_reason


def messages_to_prompt(messages: list[dict]) -> str:
    parts = []
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        if isinstance(content, list):
            content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
        role_name = {"user": "ユーザー", "assistant": "応答", "system": "システム"}.get(role, role)
        parts.append(f"{role_name}: {content}")
    return "\n".join(parts) + "\n応答: "


def make_handler(engine: MemoryEngine):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, data, status=200):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/v1/models":
                self.send_json({
                    "object": "list",
                    "data": [{"id": "tiny-titans-cpu", "object": "model", "created": 0, "owned_by": "local"}],
                })
            else:
                self.send_json({"error": "not found"}, 404)

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                self.send_json({"error": "not found"}, 404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                request = json.loads(self.rfile.read(length))
                prompt = messages_to_prompt(request.get("messages", []))
                max_tokens = min(int(request.get("max_tokens", 120)), 512)
                temperature = float(request.get("temperature", 0.0))
                text, prompt_tokens, completion_tokens, finish_reason = engine.generate(
                    prompt, max_tokens, temperature
                )
                with EXPERIENCE_PATH.open("a", encoding="utf-8") as f:
                    f.write(
                        json.dumps({"time": time.time(), "prompt": prompt, "response": text}, ensure_ascii=False)
                        + "\n"
                    )
                self.send_json({
                    "id": "chatcmpl-" + uuid.uuid4().hex,
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": request.get("model", "tiny-titans-cpu"),
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": text},
                            "finish_reason": finish_reason,
                        }
                    ],
                    "usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": prompt_tokens + completion_tokens,
                    },
                })
            except Exception as exc:
                self.send_json({"error": {"message": str(exc), "type": "server_error"}}, 500)

        def log_message(self, fmt, *args):
            print(fmt % args, flush=True)

    return Handler


if __name__ == "__main__":
    engine = MemoryEngine()
    print(
        f"serving tiny-titans-cpu ({engine.arch}, ckpt={engine.checkpoint_path.name}) "
        f"on http://127.0.0.1:{PORT}/v1",
        flush=True,
    )
    ThreadingHTTPServer(("127.0.0.1", PORT), make_handler(engine)).serve_forever()
