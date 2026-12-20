from pathlib import Path
p = Path('test_server_event_memory.py')
src = p.read_text()
fixture = '''# game1400: vague-time verb-change correction — `子供の頃泳いだ` + `いや、走った` acked
# while the original survived and the input wrote timeless beside it (the #1276 class in
# undated shape — vague events carry no dates and the pairing gates required exactly one).
# zero dates IS unambiguous (one undated instance); the rewrite machinery is surface-based
import copy as _copy1400
game1400_saved_index = _copy1400.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1400_w1 = post("子供の頃泳いだ")
game1400_c1 = post("いや、走った")
game1400_state1 = srv.experience_index.get("泳ぎ") is None and srv.experience_index.get("走り") == ["子供の頃走った"]
game1400_w2 = post("学生時代映画を見た")
game1400_c2 = post("いや、泳いだ")
game1400_state2 = srv.experience_index.get("映画") is None and srv.experience_index.get("泳ぎ") == ["学生時代泳いだ"]
game1400_w3 = post("昔々計測館に行った")
game1400_c3 = post("いや、走った")
game1400_state3 = srv.experience_index.get("計測館") is None and srv.experience_index.get("走り") == ["昔々走った"]
game1400_q = post("子供の頃何をした？")
srv.experience_index.clear()
srv.experience_index.update(game1400_saved_index)
game1400_ok = all((
    game1400_state1,
    game1400_state2,
    game1400_state3,
    "子供の頃走った" in game1400_q,
))
assert isinstance(game1400_ok, bool)
print("game1400_vague_time_correction_ok:", game1400_ok)

game1228_ok = all(('''
old = 'game1228_ok = all(('
idx = src.find(old)
assert idx > 0
src = src[:idx] + fixture + src[idx+len(old):]
old2 = '    "game1398_vague_era_time_ok": game1398_ok,'
assert old2 in src
src = src.replace(old2, old2 + '\n    "game1400_vague_time_correction_ok": game1400_ok,', 1)
p.write_text(src)
print('fixture added')
compile(src, 'test_server_event_memory.py', 'exec')
print('compiles')
