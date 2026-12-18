from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1184 modal/imperative auxiliary fragment guard。'''
new='''#1185 single-kanji adjective restore。#1181 fragment guardの誤爆で`母は強い`等の正当i-adjectiveが
# 遮断されていたself-regression——pre-strip evidenceで判別し両立。verb fragment guardは無退行必須。
import copy as _copy1185
game1185_saved_index = _copy1185.deepcopy(dict(srv.experience_index))
game1185_saved_knowledge = _copy1185.deepcopy(dict(srv.knowledge_index))
for game1185_input, game1185_expected in (("母は強い", "強い"), ("母は弱い", "弱い"), ("母は速い", "速い"), ("母は怖い", "怖い")):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1185_input)
    if srv.knowledge_index.get("母") != [game1185_expected]:
        game1185_bad = game1185_input
        break
else:
    game1185_bad = None
for game1185_input in ("母は泳いだって", "母は読んだって", "母は泳いだ", "母は読んだ"):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1185_input)
    if srv.knowledge_index.get("母") in (["泳い"], ["読ん"]):
        game1185_bad2 = game1185_input
        break
else:
    game1185_bad2 = None
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1185_saved_index)
srv.knowledge_index.update(game1185_saved_knowledge)
game1185_ok = all((
    game1185_bad is None,
    game1185_bad2 is None,
))
print("game1185_single_kanji_adjective_restore_ok:", game1185_ok)

#1184 modal/imperative auxiliary fragment guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1184_modal_imperative_fragment_ok": game1184_ok,'''
new3='''    "game1185_single_kanji_adjective_restore_ok": game1185_ok,
    "game1184_modal_imperative_fragment_ok": game1184_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1185 inserted')
