from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1123 redated subordinate extraction。'''
new='''#1124 chain cancellation recomposition。`映画を見て本を読んだ`+`いや、本を読まなかった`で
# chain surface全体削除で他clause assertion(`映画を見`)が消失するdata loss corruption——
# scan 23で全cancellation連鎖が同classと確認。cancelled clauseのみ除去し残りを再構成
# (final取消ならte→past機械変換)+rekey。映画/本/手紙/音楽は確立済み。
import copy as _copy1124
game1124_saved_index = _copy1124.deepcopy(dict(srv.experience_index))
game1124_saved_knowledge = _copy1124.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1124_final = post("いや、本を読まなかった")
game1124_final_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んで手紙を書いた")
game1124_mid = post("いや、本を読まなかった")
game1124_mid_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1124_first = post("いや、映画を見なかった")
game1124_first_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1124_saved_index)
srv.knowledge_index.update(game1124_saved_knowledge)
game1124_ok = all((
    game1124_final == "はい。",
    game1124_final_keys == {"映画": ["昨日映画を見た"], "本": ["昨日本を読まなかった"]},
    game1124_mid == "はい。",
    game1124_mid_keys == {"映画": ["昨日映画を見て手紙を書いた"], "手紙": ["昨日映画を見て手紙を書いた"], "本": ["昨日本を読まなかった"]},
    game1124_first == "はい。",
    game1124_first_keys == {"本": ["昨日本を読んだ"], "映画": ["昨日映画を見なかった"]},
))
print("game1124_chain_cancellation_recomposition_ok:", game1124_ok)

#1123 redated subordinate extraction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1123_redated_subordinate_extraction_ok": game1123_ok,'''
new3='''    "game1124_chain_cancellation_recomposition_ok": game1124_ok,
    "game1123_redated_subordinate_extraction_ok": game1123_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1124 inserted')
