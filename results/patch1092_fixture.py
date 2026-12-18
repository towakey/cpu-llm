from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1091 adjunct substitution correction。'''
new='''#1092 time+adjunct simultaneous correction。`昨日母に手紙を送った`後の`いや、おととい父に手紙を送った`は
# 訂正inputが自前のtime prefixを持ち、#1091のrewriteは隣接eventのtimeを保持するためtime訂正を
# 黙ってdropするcorruptionだった。adjunct_replace tupleにcorrection input timeを載せ、surfaceは
# correction timeで再構築しdate metadataはredate armと同じdirection-aware再解決を行う。
# 母/父/手紙は確立済み。
import copy as _copy1092
game1092_saved_index = _copy1092.deepcopy(dict(srv.experience_index))
game1092_saved_knowledge = _copy1092.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送った")
game1092_corr = post("いや、おととい父に手紙を送った")
game1092_keys = srv.experience_index.get("手紙") == ["2日前手紙を父に送った"] and srv.experience_index.get("父") == ["2日前手紙を父に送った"] and "母" not in srv.experience_index
game1092_newdate = post("おととい父に手紙を送った？")
game1092_olddate = post("昨日父に手紙を送った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送った")
post("いや、父に手紙を送った")
game1092_plain = srv.experience_index.get("手紙") == ["昨日手紙を父に送った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1092_saved_index)
srv.knowledge_index.update(game1092_saved_knowledge)
game1092_ok = all((
    game1092_keys, game1092_plain,
    game1092_newdate == "2日前手紙を父に送った。",
    game1092_olddate == "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。",
    game1092_corr == "はい。",
))
print("game1092_time_adjunct_correction_ok:", game1092_ok)

#1091 adjunct substitution correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1091_adjunct_substitution_correction_ok": game1091_ok,'''
new3='''    "game1092_time_adjunct_correction_ok": game1092_ok,
    "game1091_adjunct_substitution_correction_ok": game1091_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1092 inserted')
