from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1143 past habitual frame。'''
new='''#1144 freq訂正。`毎日走った`+`いや、毎朝走った`でfreq語がtime-like leading slotにあるため
# body同一のfreq相違訂正はfreq substitution——従来は独立write化し撤回freq claimが生存する
# correction-ack without effect。adjacency-gatedのsurface rewrite。走り/映画/泳ぎは確立済み。
import copy as _copy1144
game1144_saved_index = _copy1144.deepcopy(dict(srv.experience_index))
game1144_saved_knowledge = _copy1144.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("毎日走った")
game1144_corr = post("いや、毎朝走った")
game1144_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("毎日映画を見た")
game1144_obj = post("いや、毎週映画を見た")
game1144_obj_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("毎日走った")
game1144_mismatch = post("いや、毎朝泳いだ")
game1144_mismatch_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1144_saved_index)
srv.knowledge_index.update(game1144_saved_knowledge)
game1144_ok = all((
    game1144_corr == "はい。",
    game1144_keys == {"走り": ["毎朝走った"]},
    game1144_obj == "はい。",
    game1144_obj_keys == {"映画": ["毎週映画を見た"]},
    game1144_mismatch_keys == {"走り": ["毎日走った"], "泳ぎ": ["毎朝泳いだ"]},
))
print("game1144_freq_correction_ok:", game1144_ok)

#1143 past habitual frame。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1143_past_habitual_frame_ok": game1143_ok,'''
new3='''    "game1144_freq_correction_ok": game1144_ok,
    "game1143_past_habitual_frame_ok": game1143_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1144 inserted')
