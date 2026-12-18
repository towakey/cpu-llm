from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1142 freq episodic write guard。'''
new='''#1143 past habitual frame。#1142でguardした`毎日走った`/`毎日映画を見た`は自然な日本語で
# self-log核心語彙——progressive framesと同設計(verbatim保存+occurrence inference無し)でframe化。
# negative除外(habit-interruptionは別意味論)。query側object freq stripでexact query開通。
# 走り/映画/雑誌は確立済み。
import copy as _copy1143
game1143_saved_index = _copy1143.deepcopy(dict(srv.experience_index))
game1143_saved_knowledge = _copy1143.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1143_intra = post("毎日走った")
game1143_intra_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1143_intra_q = post("毎日走った？")
game1143_obj = post("毎日映画を見た")
game1143_obj_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1143_obj_q = post("毎日映画を見た？")
game1143_obj_recall = post("映画の経験は？")
game1143_neg = post("毎日映画を見なかった")
game1143_neg_keys = dict(game1143_obj_keys) if not game1143_neg.startswith("すみません") else "rejected"
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1143_saved_index)
srv.knowledge_index.update(game1143_saved_knowledge)
game1143_ok = all((
    game1143_intra == "はい。",
    game1143_intra_keys == {"走り": ["毎日走った"]},
    game1143_intra_q == "毎日走った。",
    game1143_obj == "はい。",
    game1143_obj_keys == {"走り": ["毎日走った"], "映画": ["毎日映画を見た"]},
    game1143_obj_q == "毎日映画を見た。",
    game1143_obj_recall.startswith("毎日"),
    game1143_neg.startswith("すみません"),
))
print("game1143_past_habitual_frame_ok:", game1143_ok)

#1142 freq episodic write guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1142_freq_episodic_write_guard_ok": game1142_ok,'''
new3='''    "game1143_past_habitual_frame_ok": game1143_ok,
    "game1142_freq_episodic_write_guard_ok": game1142_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1143 inserted')
