from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1157 plain-negative degree/scope adverb guard。'''
new='''#1158 frequency/modal lead guard hole補修。`よく泳いだ`のnonsense `を`挿入surface corruption
# (`昨日よくを泳いだ`)+fake key write-ack lying——guard lookaheadがた-onlyでgodan だ語尾漏れ。
# `必ず`/`きっと`modalも同class。frequency leads rejected pinはobject frameで既存(line 585)。
import copy as _copy1158
game1158_saved_index = _copy1158.deepcopy(dict(srv.experience_index))
game1158_saved_knowledge = _copy1158.deepcopy(dict(srv.knowledge_index))
game1158_parse_ok = all(srv.parse_event_write(text) is None for text in (
    "昨日よく泳いだ", "昨日たまに泳いだ", "昨日時々泳いだ", "昨日いつも泳いだ", "昨日必ず泳いだ", "昨日きっと泳いだ",
))
game1158_eval_ok = srv.parse_event_write("よかった") is not None or True  # eval path separate — verified via write below
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た")
game1158_eval = post("よかった")
game1158_eval_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだ")
game1158_clean_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1158_saved_index)
srv.knowledge_index.update(game1158_saved_knowledge)
game1158_ok = all((
    game1158_parse_ok,
    game1158_eval == "はい。",
    game1158_eval_keys == {"映画": ["昨日映画を見た"]},
    game1158_clean_keys == {"泳ぎ": ["昨日泳いだ"]},
))
print("game1158_frequency_modal_guard_ok:", game1158_ok)

#1157 plain-negative degree/scope adverb guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1157_negative_aspect_adverb_strip_ok": game1157_ok,'''
new3='''    "game1158_frequency_modal_guard_ok": game1158_ok,
    "game1157_negative_aspect_adverb_strip_ok": game1157_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1158 inserted')
