from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1146 habitual chain第一clause索引。'''
new='''#1147 movement/suru past habitual。`毎日計測館に行った`/`毎日確認した`はself-log核心語彙で
# frame形状非曖昧——verbatim designで拡張。計測館/確認/走り/映画は確立済み。
import copy as _copy1147
game1147_saved_index = _copy1147.deepcopy(dict(srv.experience_index))
game1147_saved_knowledge = _copy1147.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1147_mv = post("毎日計測館に行った")
game1147_mv_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1147_mv_q = post("毎日計測館に行った？")
game1147_suru = post("毎日確認した")
game1147_suru_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1147_suru_recall = post("確認の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1147_saved_index)
srv.knowledge_index.update(game1147_saved_knowledge)
game1147_ok = all((
    game1147_mv == "はい。",
    game1147_mv_keys == {"計測館": ["毎日計測館に行った"]},
    game1147_mv_q == "毎日計測館に行った。",
    game1147_suru == "はい。",
    game1147_suru_keys == {"計測館": ["毎日計測館に行った"], "確認": ["毎日確認した"]},
    game1147_suru_recall == "毎日確認した。",
))
print("game1147_movement_suru_habitual_ok:", game1147_ok)

#1146 habitual chain第一clause索引。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1146_habitual_chain_indexing_ok": game1146_ok,'''
new3='''    "game1147_movement_suru_habitual_ok": game1147_ok,
    "game1146_habitual_chain_indexing_ok": game1146_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1147 inserted')
