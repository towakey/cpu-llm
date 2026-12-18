from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1144 freq訂正。'''
new='''#1145 habitual adjunct indexing。#1143のframeにはplace slotが無く`毎日家で映画を見た`が
# fake object`家で映画` corruption化。place slot追加+extraction freq strip+episodic同型の
# adjunct post-object canonical化でchain-skip誤matchを回避。家/映画/母は確立済み。
import copy as _copy1145
game1145_saved_index = _copy1145.deepcopy(dict(srv.experience_index))
game1145_saved_knowledge = _copy1145.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1145_place = post("毎日家で映画を見た")
game1145_place_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1145_place_recall = post("家の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
game1145_comp = post("毎日母と映画を見た")
game1145_comp_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1145_comp_recall = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1145_saved_index)
srv.knowledge_index.update(game1145_saved_knowledge)
game1145_ok = all((
    game1145_place == "はい。",
    game1145_place_keys == {"映画": ["毎日映画を家で見た"], "家": ["毎日映画を家で見た"]},
    game1145_place_recall == "毎日映画を家で見た。",
    game1145_comp == "はい。",
    game1145_comp_keys == {"映画": ["毎日映画を母と見た"], "母": ["毎日映画を母と見た"]},
    game1145_comp_recall == "毎日映画を母と見た。",
))
print("game1145_habitual_adjunct_indexing_ok:", game1145_ok)

#1144 freq訂正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1144_freq_correction_ok": game1144_ok,'''
new3='''    "game1145_habitual_adjunct_indexing_ok": game1145_ok,
    "game1144_freq_correction_ok": game1144_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1145 inserted')
