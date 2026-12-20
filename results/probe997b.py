import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH", "KNOWLEDGE_PATH", "IMPORTANCE_PATH", "EXPERIENCE_INDEX_PATH", "EXPERIENCE_PATH"):
    os.environ[name] = str(ROOT / "results" / ("probe997_" + name.lower()))
import sys
sys.path.insert(0, str(ROOT))
import memory_server as srv

cases = [
    "明日買い物に行ってくる",
    "明日買い物に行く",
    "明日買い物に行きます",
    "明日買い物に行ってきます",
    "午後は買い物に行ってくる",
    "明日図書館に行ってくる",
    "明日歯医者3時だった",
    "明日友人とランチ",
    "おはよう。今日は洗濯した",
    "明日映画を見ましたか",
    "明日映画を見ますか",
    "昨日映画を見ませんでしたか",
]
for text in cases:
    print(text)
    print("  write:", srv.parse_event_write(text))
    print("  multi:", srv.parse_event_write_multi(text))
    print("  timeq:", srv.parse_time_query(text))
    print("  casual:", srv.parse_experience_casual_query(text))
