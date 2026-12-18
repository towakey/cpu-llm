from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1094 bare-da verb-past ambiguity guard。'''
new='''#1095 exact restatement correction noop。`昨日母に手紙を送った`後の`いや、母に手紙を送った`(同adjunct+
# 同action+同objectのrestatement)は訂正対象がなく、independent-write fallthroughがtimeless duplicateを
# 同じclaimの隣に保存していた(scan 10)。`noop` kindを新設しackのみでmemory不変——unknown kindは
# dispatch最終elseのdelete armに落ちるため明示的noop arm必須。母/手紙は確立済み。
import copy as _copy1095
game1095_saved_index = _copy1095.deepcopy(dict(srv.experience_index))
game1095_saved_knowledge = _copy1095.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送った")
game1095_corr = post("いや、母に手紙を送った")
game1095_nodup = srv.experience_index.get("手紙") == ["昨日手紙を母に送った"] and srv.experience_index.get("母") == ["昨日手紙を母に送った"]
game1095_exact = post("昨日母に手紙を送った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送った")
post("いや、父に手紙を送った")
game1095_real = srv.experience_index.get("手紙") == ["昨日手紙を父に送った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1095_saved_index)
srv.knowledge_index.update(game1095_saved_knowledge)
game1095_ok = all((
    game1095_nodup, game1095_real,
    game1095_exact == "昨日手紙を母に送った。",
    game1095_corr == "はい。",
))
print("game1095_restatement_correction_noop_ok:", game1095_ok)

#1094 bare-da verb-past ambiguity guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1094_bare_da_verb_past_guard_ok": game1094_ok,'''
new3='''    "game1095_restatement_correction_noop_ok": game1095_ok,
    "game1094_bare_da_verb_past_guard_ok": game1094_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1095 inserted')
