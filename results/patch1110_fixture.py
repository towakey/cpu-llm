from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1109 movement-object chain pre-movement adjunct indexing。'''
new='''#1110 pure time correction restatement。`いや、おととい映画を見た`はsurfaceがtime prefix以外
# 同一——fallthroughでcontradicted originalの隣にduplicateを保存していたsystematic gap(全frame)。
# rest-string equalityはparts parse不要でchain surfaceも同armで開通。redate applicationは既存。
# 映画/本/母/父/手紙は確立済み。
import copy as _copy1110
game1110_saved_index = _copy1110.deepcopy(dict(srv.experience_index))
game1110_saved_knowledge = _copy1110.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た")
game1110_corr = post("いや、おととい映画を見た")
game1110_surface = srv.experience_index.get("映画")
game1110_old_q = post("昨日映画を見た？")
game1110_new_q = post("おととい映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1110_chain_corr = post("いや、おととい映画を見て本を読んだ")
game1110_chain_surface = srv.experience_index.get("映画")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1110_saved_index)
srv.knowledge_index.update(game1110_saved_knowledge)
game1110_ok = all((
    game1110_corr == "はい。",
    game1110_surface == ["2日前映画を見た"],
    game1110_old_q == "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。",
    game1110_new_q == "2日前映画を見た。",
    game1110_chain_corr == "はい。",
    game1110_chain_surface == ["2日前映画を見て本を読んだ"],
))
print("game1110_time_correction_restatement_ok:", game1110_ok)

#1109 movement-object chain pre-movement adjunct indexing。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1109_movement_chain_adjunct_ok": game1109_ok,'''
new3='''    "game1110_time_correction_restatement_ok": game1110_ok,
    "game1109_movement_chain_adjunct_ok": game1109_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1110 inserted')
