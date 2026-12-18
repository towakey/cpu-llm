from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1117 subordinate negative inverse correction。'''
new='''#1118 chain inverse recomposition。chain最終clause否定へのinverse訂正(`映画を見て本を読ま
# なかった`+`いや、本を読んだ`)がdelete+writeでpositive clause`映画を見`ごと消失するdata loss
# corruption。否定clauseのみin-placeでpolarity flip(`映画を見て本を読んだ`へ)。更にreindexが
# chain第一clause objectをcompound extractionに含めず映画key消失——extraction拡張で修正。
# 映画/本/音楽は確立済み。
import copy as _copy1118
game1118_saved_index = _copy1118.deepcopy(dict(srv.experience_index))
game1118_saved_knowledge = _copy1118.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読まなかった")
game1118_corr = post("いや、本を読んだ")
game1118_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1118_surface = srv.experience_index.get("本")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞かなかった")
game1118_nagara = post("いや、音楽を聞いた")
game1118_nagara_surface = srv.experience_index.get("音楽")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1118_saved_index)
srv.knowledge_index.update(game1118_saved_knowledge)
game1118_ok = all((
    game1118_corr == "はい。",
    game1118_keys == ["映画", "本"],
    game1118_surface == ["昨日映画を見て本を読んだ"],
    game1118_nagara == "はい。",
    game1118_nagara_surface == ["昨日走りながら音楽を聞いた"],
))
print("game1118_chain_inverse_recomposition_ok:", game1118_ok)

#1117 subordinate negative inverse correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1117_subordinate_inverse_correction_ok": game1117_ok,'''
new3='''    "game1118_chain_inverse_recomposition_ok": game1118_ok,
    "game1117_subordinate_inverse_correction_ok": game1117_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1118 inserted')
