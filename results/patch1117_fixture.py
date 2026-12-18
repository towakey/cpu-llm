from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1116 mid-chain cancellation fragment。'''
new='''#1117 subordinate negative inverse correction。`昨日走りながら音楽を聞かなかった`へのpositive
# inverse訂正(`いや、音楽を聞いた`)がnagara prefixでobject-frame parse不通——negative memoryと
# positive writeが矛盾併存するcorrection-ack without effect。object clauseはsurface内で contiguous
# なのでfragment match(#1114と同leniency envelope)。音楽/走り/本は確立済み。
import copy as _copy1117
game1117_saved_index = _copy1117.deepcopy(dict(srv.experience_index))
game1117_saved_knowledge = _copy1117.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞かなかった")
game1117_corr = post("いや、音楽を聞いた")
game1117_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1117_surface = srv.experience_index.get("音楽")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1117_saved_index)
srv.knowledge_index.update(game1117_saved_knowledge)
game1117_ok = all((
    game1117_corr == "はい。",
    game1117_keys == ["音楽"],
    game1117_surface == ["昨日音楽を聞いた"],
))
print("game1117_subordinate_inverse_correction_ok:", game1117_ok)

#1116 mid-chain cancellation fragment。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1116_midchain_cancellation_ok": game1116_ok,'''
new3='''    "game1117_subordinate_inverse_correction_ok": game1117_ok,
    "game1116_midchain_cancellation_ok": game1116_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1117 inserted')
