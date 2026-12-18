from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1126 intransitive pure time correction。'''
new='''#1127 tari cancellation recomposition。`映画を見たり本を読んだりした`+`いや、本を読まなかった`で
# te-chainと同data loss(scan 25-A)——全surface削除で他listing assertion消失。connective-based split
# (object charsetはた/だ/りを除外できず貪欲fusion)でcancelled clauseのみ除去、残1clauseはたり→た
# 機械変換、2clause以上はたり listing維持。映画/本/手紙は確立済み。
import copy as _copy1127
game1127_saved_index = _copy1127.deepcopy(dict(srv.experience_index))
game1127_saved_knowledge = _copy1127.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たり本を読んだりした")
game1127_cancel = post("いや、本を読まなかった")
game1127_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たり本を読んだり手紙を書いたりした")
game1127_mid = post("いや、本を読まなかった")
game1127_mid_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1127_saved_index)
srv.knowledge_index.update(game1127_saved_knowledge)
game1127_ok = all((
    game1127_cancel == "はい。",
    game1127_keys == {"映画": ["昨日映画を見た"], "本": ["昨日本を読まなかった"]},
    game1127_mid == "はい。",
    game1127_mid_keys == {"映画": ["昨日映画を見たり手紙を書いたりした"], "手紙": ["昨日映画を見たり手紙を書いたりした"], "本": ["昨日本を読まなかった"]},
))
print("game1127_tari_cancellation_recomposition_ok:", game1127_ok)

#1126 intransitive pure time correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1126_intransitive_pure_time_correction_ok": game1126_ok,'''
new3='''    "game1127_tari_cancellation_recomposition_ok": game1127_ok,
    "game1126_intransitive_pure_time_correction_ok": game1126_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1127 inserted')
