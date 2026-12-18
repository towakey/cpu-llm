from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1162 zuni verb-change訂正。'''
new='''#1163 particle-less suffixed clockのに復元。`昨日9時半ごろ泳いだ`の`ごろ`fake key+
# nonsense `を` insertion write-ack lying——casual ni-dropがobject frame誤認。atomic group
# 必須(backtrackで`半にごろに`mangling)。泳ぎは確立済み。
import copy as _copy1163
game1163_saved_index = _copy1163.deepcopy(dict(srv.experience_index))
game1163_saved_knowledge = _copy1163.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日9時半ごろ泳いだ")
game1163_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1163_a_q = post("昨日泳いだ？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日9時すぎ泳いだ")
game1163_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日9時半ごろに泳いだ")
game1163_c_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1163_saved_index)
srv.knowledge_index.update(game1163_saved_knowledge)
game1163_ok = all((
    game1163_a_keys == {"泳ぎ": ["昨日9時半ごろに泳いだ"]},
    game1163_a_q == "昨日9時半ごろに泳いだ。",
    game1163_b_keys == {"泳ぎ": ["昨日9時すぎに泳いだ"]},
    game1163_c_keys == {"泳ぎ": ["昨日9時半ごろに泳いだ"]},
))
print("game1163_clock_ni_restoration_ok:", game1163_ok)

#1162 zuni verb-change訂正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1162_zuni_verb_change_correction_ok": game1162_ok,'''
new3='''    "game1163_clock_ni_restoration_ok": game1163_ok,
    "game1162_zuni_verb_change_correction_ok": game1162_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1163 inserted')
