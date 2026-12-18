from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1163 particle-less suffixed clockのに復元。'''
new='''#1164 object frame clock-suffix fusion修正。`昨日9時すぎに映画を見た`の`すぎに映画`fake
# object corruption(pre-existing、#1163で露出拡大)——hiragana peelがclock suffixを誤認。
# 半ごろstack suffixもclock regex未対応だった。映画は確立済み。
import copy as _copy1164
game1164_saved_index = _copy1164.deepcopy(dict(srv.experience_index))
game1164_saved_knowledge = _copy1164.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日9時すぎに映画を見た")
game1164_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1164_a_q = post("昨日映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日9時半ごろ映画を見た")
game1164_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1164_saved_index)
srv.knowledge_index.update(game1164_saved_knowledge)
game1164_ok = all((
    game1164_a_keys == {"映画": ["昨日9時すぎに映画を見た"]},
    game1164_a_q == "昨日9時すぎに映画を見た。",
    game1164_b_keys == {"映画": ["昨日9時半ごろに映画を見た"]},
))
print("game1164_clock_suffix_object_fusion_ok:", game1164_ok)

#1163 particle-less suffixed clockのに復元。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1163_clock_ni_restoration_ok": game1163_ok,'''
new3='''    "game1164_clock_suffix_object_fusion_ok": game1164_ok,
    "game1163_clock_ni_restoration_ok": game1163_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1164 inserted')
