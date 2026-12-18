from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1129 adjunct-clause cancellation recomposition。'''
new='''#1130 pure time correction candidate scan。cancellation直後はdiscourse targetがnegative write側で
# adjacent-gated redateが届かず、positive remainderへのtime訂正がack+独立write化するcorrection-ack
# without effect(scan 28-F)。input自体がobject+actionを完全指定——topic bucket内rest-string equality
# modulo timeは既に一意な証拠。exactly-one-candidate gate、object/intransitive両frame。映画/本/走り/
# 音楽は確立済み。
import copy as _copy1130
game1130_saved_index = _copy1130.deepcopy(dict(srv.experience_index))
game1130_saved_knowledge = _copy1130.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
post("いや、本を読まなかった")
game1130_corr = post("いや、おととい映画を見た")
game1130_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞いた")
post("いや、音楽を聞かなかった")
game1130_intr = post("いや、おととい走った")
game1130_intr_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1130_saved_index)
srv.knowledge_index.update(game1130_saved_knowledge)
game1130_ok = all((
    game1130_corr == "はい。",
    game1130_keys == {"映画": ["2日前映画を見た"], "本": ["昨日本を読まなかった"]},
    game1130_intr == "はい。",
    game1130_intr_keys == {"走り": ["2日前走った"], "音楽": ["昨日音楽を聞かなかった"]},
))
print("game1130_pure_time_correction_candidate_scan_ok:", game1130_ok)

#1129 adjunct-clause cancellation recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1129_adjunct_clause_cancellation_recomposition_ok": game1129_ok,'''
new3='''    "game1130_pure_time_correction_candidate_scan_ok": game1130_ok,
    "game1129_adjunct_clause_cancellation_recomposition_ok": game1129_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1130 inserted')
