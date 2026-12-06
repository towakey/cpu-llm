# isolate whether newline topic-event failure comes from rewrites or the serialization itself
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/topic_newline_rewrite_probe.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_topic_newline_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_topic_newline_knowledge.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_topic_newline_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_topic_newline_log.jsonl")
sys.path.insert(0, str(ROOT))
import memory_server as srv

EVENTS = ["昨日音楽を聞きました", "今日音楽を録音しました", "今朝音楽を編集しました"]
EXPECTED = "\n".join(EVENTS) + "。"
PROMPT = "ユーザー: 音楽の経験は？\n応答: "

def write(events):
    srv.memory_state = srv.update_memory(srv.encode(srv.canonical_event_text("音楽", events)), srv.memory_state)

def recall():
    actual, _, tokens = srv.generate(PROMPT, max_tokens=120, temperature=0.0, memory_text="")
    return {"actual": actual, "exact": actual == EXPECTED, "completion_tokens": tokens}

srv.memory_state = None
write(EVENTS)
final_only = recall()
srv.memory_state = None
for count in (1, 2, 3):
    write(EVENTS[:count])
rewritten = recall()
srv.memory_state = None
srv.memory_state = srv.update_memory(srv.encode("ユーザー: ダミーは？\n応答: なしです。◆\n"), srv.memory_state)
write(EVENTS)
after_other = recall()
result = {"expected": EXPECTED, "final_only": final_only, "rewritten": rewritten, "after_other_episode": after_other}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
