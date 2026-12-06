# server-side hierarchical memory test: knowledge_index reconsolidates an evicted canonical episode
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_reconsolidation.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_reconsolidation_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_reconsolidation_knowledge.json")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

topic = "日本語"
aspects = ["かつての日本領だった国"]
srv.knowledge_index[topic] = list(aspects)
srv.save_knowledge(srv.knowledge_index)
srv.memory_state = None

first = srv.reconsolidate_topic(topic)
prompt_ids = srv.encode(f"ユーザー: 好きな{topic}は？\n応答: ")
present = srv.cache_has_prompt(srv.memory_state, prompt_ids)
second = srv.reconsolidate_topic(topic)
actual, _, _ = srv.generate(f"ユーザー: 好きな{topic}は？\n応答: ", max_tokens=80, temperature=0.0, memory_text="")
expected = aspects[0] + "です。"

write_messages = [{"role": "user", "content": "好きな食べ物はすしです"}]
write_text = srv.latest_user_memory_text(write_messages)
knowledge_write_ok = srv.knowledge_index.get("食べ物") == ["すし"] and "応答: すしです。◆" in write_text

result = {
    "first_reconsolidated": first,
    "prompt_present": present,
    "second_reconsolidated": second,
    "expected": expected,
    "actual": actual,
    "exact": actual == expected,
    "knowledge_write_ok": knowledge_write_ok,
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
