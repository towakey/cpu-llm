from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1164 object frame clock-suffix fusion修正。'''
new='''#1165 bare godan nakya stem topic化。`明日泳がなきゃ`の`泳が`non-word fake key write-ack
# lying——連用形topicでintransitive frameとretrieval統一。泳ぎ/牛乳/確認は確立済み。
import copy as _copy1165
game1165_saved_index = _copy1165.deepcopy(dict(srv.experience_index))
game1165_saved_knowledge = _copy1165.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日泳がなきゃ")
game1165_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1165_a_q = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日泳がないと")
game1165_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日牛乳買わなきゃ")
game1165_c_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1165_saved_index)
srv.knowledge_index.update(game1165_saved_knowledge)
game1165_ok = all((
    game1165_a_keys == {"泳ぎ": ["明日泳がなきゃ"]},
    game1165_a_q == "明日泳がなきゃ。",
    game1165_b_keys == {"泳ぎ": ["明日泳がないと"]},
    game1165_c_keys == {"牛乳": ["明日牛乳買わなきゃ"]},
))
print("game1165_nakya_stem_topic_ok:", game1165_ok)

#1164 object frame clock-suffix fusion修正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1164_clock_suffix_object_fusion_ok": game1164_ok,'''
new3='''    "game1165_nakya_stem_topic_ok": game1165_ok,
    "game1164_clock_suffix_object_fusion_ok": game1164_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1165 inserted')
