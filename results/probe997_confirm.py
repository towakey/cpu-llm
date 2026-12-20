import os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ("MEMORY_PATH","KNOWLEDGE_PATH","IMPORTANCE_PATH","EXPERIENCE_INDEX_PATH","EXPERIENCE_PATH"):
 os.environ[name]=str(ROOT/'results'/('probe997confirm_'+name.lower()))
 Path(os.environ[name]).unlink(missing_ok=True)
sys.path.insert(0,str(ROOT))
import memory_server as srv
print('parse plan',srv.parse_event_write('明日乾物屋に行ってくる'))
print('parse actual',srv.parse_event_write('今日乾物屋に行ってきた'))
print('future match direct',srv.future_plan_action_matches('行ってくる予定','行ってきた'))
print('future match particle direct',srv.future_plan_action_matches('乾物屋に行ってくる予定','乾物屋に行ってきた'))
print('bare plan',srv.bare_action_for_event('乾物屋','明日乾物屋に行ってくる予定'))
print('bare actual',srv.bare_action_for_event('乾物屋','今日乾物屋に行ってきた'))
print('semantic plan',srv.semantic_event_action_parts('乾物屋','明日乾物屋に行ってくる予定'))
print('semantic actual',srv.semantic_event_action_parts('乾物屋','今日乾物屋に行ってきた'))
