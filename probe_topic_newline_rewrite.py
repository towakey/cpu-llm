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

def write(events, semantic_update=True):
    srv.memory_state = srv.update_memory(srv.encode(srv.canonical_event_text("音楽", events)), srv.memory_state, semantic_update=semantic_update)

def recall():
    actual, _, tokens = srv.generate(PROMPT, max_tokens=120, temperature=0.0, memory_text="")
    return {"actual": actual, "exact": actual == EXPECTED, "completion_tokens": tokens}

srv.memory_state = None
write(EVENTS)
final_only = recall()
srv.memory_state = None
write(EVENTS, semantic_update=False)
copy_only_final = recall()
srv.memory_state = None
for count in (1, 2, 3):
    write(EVENTS[:count])
rewritten = recall()
srv.memory_state = None
for count in (1, 2, 3):
    write(EVENTS[:count], semantic_update=False)
copy_only_rewritten = recall()
srv.memory_state = None
write(EVENTS[:1], semantic_update=True)
write(EVENTS[:2], semantic_update=False)
write(EVENTS[:3], semantic_update=False)
first_semantic_rewritten = recall()
srv.memory_state = None
write(EVENTS[:1], semantic_update=False)
write(EVENTS[:2], semantic_update=False)
write(EVENTS[:3], semantic_update=True)
latest_semantic_rewritten = recall()
srv.memory_state = None
srv.memory_state = srv.update_memory(srv.encode("ユーザー: ダミーは？\n応答: なしです。◆\n"), srv.memory_state)
write(EVENTS)
after_other = recall()
result = {"expected": EXPECTED, "final_only": final_only, "copy_only_final": copy_only_final, "rewritten": rewritten, "copy_only_rewritten": copy_only_rewritten, "first_semantic_rewritten": first_semantic_rewritten, "latest_semantic_rewritten": latest_semantic_rewritten, "after_other_episode": after_other}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
