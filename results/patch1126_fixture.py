from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1125 nagara cancellation recomposition。'''
new='''#1126 intransitive pure time correction。`昨日走った`+`いや、おととい走った`でobject frameは
# #1110 redate済みだがintransitiveは`を`gateで機械に到達せず、retracted日付assertionが修正版と
# 併存するcorrection-ack without effect(scan 24-C)。rest-string equality modulo timeはframe
# independent——objectless input専用の並行pathで同armをmirror。走り/泳ぎは確立済み。
import copy as _copy1126
game1126_saved_index = _copy1126.deepcopy(dict(srv.experience_index))
game1126_saved_knowledge = _copy1126.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走った")
game1126_corr = post("いや、おととい走った")
game1126_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1126_recall = post("走りの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだ")
game1126_oyogi = post("いや、おととい泳いだ")
game1126_oyogi_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1126_saved_index)
srv.knowledge_index.update(game1126_saved_knowledge)
game1126_ok = all((
    game1126_corr == "はい。",
    game1126_keys == {"走り": ["2日前走った"]},
    "2日前走った" in game1126_recall,
    game1126_oyogi == "はい。",
    game1126_oyogi_keys == {"泳ぎ": ["2日前泳いだ"]},
))
print("game1126_intransitive_pure_time_correction_ok:", game1126_ok)

#1125 nagara cancellation recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1125_nagara_cancellation_recomposition_ok": game1125_ok,'''
new3='''    "game1126_intransitive_pure_time_correction_ok": game1126_ok,
    "game1125_nagara_cancellation_recomposition_ok": game1125_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1126 inserted')
