from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1089 movement clause entailment。'''
new='''#1090 negative nagara chain write。`昨日走りながら音楽を聞かなかった`/`聞いていない`はnagara regexが
# past/positive endingのみでhonest-None rejectだった。negative ending(いない/なかった/ませんでした)を
# action alternationに追加——surfaceはnon-occurrenceをassertしecho verbatimでnegativeが見えるため
# truthful。cancellation pairing(`いや、走りながら音楽を聞いていない`がpositive memoryをreplace)は
# negative_positive_correction_matchがnagara surfaceをparts parseできない深い設計で残件。
# 音楽/走りは確立済み。
import copy as _copy1090
game1090_saved_index = _copy1090.deepcopy(dict(srv.experience_index))
game1090_saved_knowledge = _copy1090.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1090_write = post("昨日走りながら音楽を聞かなかった")
game1090_keys = srv.experience_index.get("音楽") == ["昨日走りながら音楽を聞かなかった"] and srv.experience_index.get("走り") == ["昨日走りながら音楽を聞かなかった"]
game1090_recall = post("音楽の経験は？")
game1090_exact = post("昨日走りながら音楽を聞かなかった？")
srv.experience_index.clear()
srv.knowledge_index.clear()
game1090_write2 = post("昨日走りながら音楽を聞いていない")
game1090_teineg = srv.experience_index.get("音楽") == ["昨日走りながら音楽を聞いていない"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1090_saved_index)
srv.knowledge_index.update(game1090_saved_knowledge)
game1090_ok = all((
    game1090_keys, game1090_teineg,
    game1090_recall == "昨日走りながら音楽を聞かなかった。",
    game1090_exact == "昨日走りながら音楽を聞かなかった。",
    game1090_write == "はい。",
    game1090_write2 == "はい。",
))
print("game1090_negative_nagara_write_ok:", game1090_ok)

#1089 movement clause entailment。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1089_movement_clause_entailment_ok": game1089_ok,'''
new3='''    "game1090_negative_nagara_write_ok": game1090_ok,
    "game1089_movement_clause_entailment_ok": game1089_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1090 inserted')
