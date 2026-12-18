from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1161 intransitive time+adjunct同時訂正。'''
new='''#1162 zuni verb-change訂正。`昨日映画を見ずに寝た`→`いや、雑誌を読まずに寝た`の
# correction-ack without effect(backlog最後の同class残件)——same action+stem差分で全rewrite。
# 映画/雑誌/寝/遊びは確立済み。
import copy as _copy1162
game1162_saved_index = _copy1162.deepcopy(dict(srv.experience_index))
game1162_saved_knowledge = _copy1162.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
post("いや、雑誌を読まずに寝た")
game1162_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1162_a_movie = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
post("いや、雑誌を見ずに寝た")
game1162_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
post("いや、雑誌を読まずに遊んだ")
game1162_c_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1162_saved_index)
srv.knowledge_index.update(game1162_saved_knowledge)
game1162_ok = all((
    game1162_a_keys == {"寝": ["昨日雑誌を読まずに寝た"], "雑誌": ["昨日雑誌を読まずに寝た"]},
    game1162_a_movie == "映画の経験はまだ覚えていません。",
    game1162_b_keys == {"寝": ["昨日雑誌を見ずに寝た"], "雑誌": ["昨日雑誌を見ずに寝た"]},
    game1162_c_keys == {"寝": ["昨日映画を見ずに寝た"], "映画": ["昨日映画を見ずに寝た"], "遊び": ["雑誌を読まずに遊んだ"], "雑誌": ["雑誌を読まずに遊んだ"]},
))
print("game1162_zuni_verb_change_correction_ok:", game1162_ok)

#1161 intransitive time+adjunct同時訂正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1161_intransitive_time_adjunct_correction_ok": game1161_ok,'''
new3='''    "game1162_zuni_verb_change_correction_ok": game1162_ok,
    "game1161_intransitive_time_adjunct_correction_ok": game1161_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1162 inserted')
