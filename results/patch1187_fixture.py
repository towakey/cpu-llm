from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1185 single-kanji adjective restore。'''
new='''#1187 time word variant canonicalization。`夕べ`/`さきほど`/`このあいだ`のtopic fusion corruption——
# 未認識time wordがtopic化するwrite-ack lying。canonical variants無退行必須。
import copy as _copy1187
game1187_saved_index = _copy1187.deepcopy(dict(srv.experience_index))
game1187_saved_knowledge = _copy1187.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("夕べ映画を見た")
game1187_a_echo = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("さきほどパンを食べた")
game1187_b_echo = post("パンの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("このあいだ泳いだ")
game1187_c_echo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("先ほど本を読んだ")
game1187_d_echo = post("本の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("この間雑誌を読んだ")
game1187_e_echo = post("雑誌の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1187_saved_index)
srv.knowledge_index.update(game1187_saved_knowledge)
game1187_ok = all((
    game1187_a_echo == "昨日映画を見た。",
    game1187_b_echo == "さっきパンを食べた。",
    game1187_c_echo == "この間泳いだ。",
    game1187_d_echo == "さっき本を読んだ。",
    game1187_e_echo == "この間雑誌を読んだ。",
))
print("game1187_time_variant_canonical_ok:", game1187_ok)

#1185 single-kanji adjective restore。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1185_single_kanji_adjective_restore_ok": game1185_ok,'''
new3='''    "game1187_time_variant_canonical_ok": game1187_ok,
    "game1185_single_kanji_adjective_restore_ok": game1185_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1187 inserted')
