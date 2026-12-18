from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1141 chain count removal。'''
new='''#1142 freq episodic write guard。`毎日走った`がfake object`毎日`で`毎日を走った`を書く
# write-ack lying corruption、chain入力は`毎日映画` fusion。habitual対応はprogressive forms
# (てる/している)のみの設計——past habitual frameは未存在でhonest-Noneがtruthful。
# 走り/野菜/確認/映画は確立済み。
import copy as _copy1142
game1142_saved_index = _copy1142.deepcopy(dict(srv.experience_index))
game1142_saved_knowledge = _copy1142.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1142_past_habit = post("毎日走った")
game1142_past_habit_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1142_obj_habit = post("毎日映画を見た")
game1142_obj_habit_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1142_prog1 = post("毎朝走ってる")
game1142_prog2 = post("毎日野菜食べてる")
game1142_prog_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1142_saved_index)
srv.knowledge_index.update(game1142_saved_knowledge)
game1142_ok = all((
    game1142_past_habit.startswith("すみません"),
    game1142_past_habit_keys == {},
    game1142_obj_habit.startswith("すみません"),
    game1142_obj_habit_keys == {},
    game1142_prog1 == "はい。",
    game1142_prog2 == "はい。",
    game1142_prog_keys == {"走り": ["毎朝走ってる"], "野菜": ["毎日野菜食べてる"]},
))
print("game1142_freq_episodic_write_guard_ok:", game1142_ok)

#1141 chain count removal。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1141_chain_count_removal_ok": game1141_ok,'''
new3='''    "game1142_freq_episodic_write_guard_ok": game1142_ok,
    "game1141_chain_count_removal_ok": game1141_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1142 inserted')
