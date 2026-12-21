import re
src = open('test_server_event_memory.py').read()
old = '''game1552_evt = {"movie1": {"topic": "映画", "event": "8月映画を見た", "dates": {"2026-08-15"}},
              "movie2": {"topic": "映画", "event": "2月映画を見た", "dates": {"2026-02-15"}}}
game1552_phrases = srv.compressed_event_phrases("映画", [e["event"] for e in game1552_evt.values()])
game1552_ok = all((
    any("・" in phrase and "にに" not in phrase for phrase in game1552_phrases),
    any("8月・2月に映画を見た" in phrase for phrase in game1552_phrases),
))'''
assert src.count(old) == 1
new = '''game1552_phrases = srv.compressed_event_phrases("映画", ["8月15日映画を見た", "2月10日映画を見た"])
game1552_ok = all((
    any("にに" not in phrase for phrase in game1552_phrases),
    any("8月15日・2月10日に映画を見た" in phrase for phrase in game1552_phrases),
))'''
src = src.replace(old, new)
open('test_server_event_memory.py','w').write(src)
print('fixture corrected')
