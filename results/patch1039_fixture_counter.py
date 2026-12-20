from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''game1039_reset()
post("昨日算定本を2回読んだ")
game1039_object_topic_count_ack = post("いや、昨日算定本を読んだのは十十回だけ")
'''
new='''game1039_reset()
post("昨日算定本を2個買った")
game1039_object_counter_ack = post("いや、十十個買った")
game1039_object_counter_state = srv.experience_index.get("算定本") == ["昨日算定本を2個買った"] and srv.experience_index.get("__counts__") == {"昨日算定本を2個買った": 1} and [key for key in srv.experience_index if not key.startswith("__")] == ["算定本"] and not srv.knowledge_index
game1039_reset()
post("昨日算定本を2回読んだ")
game1039_object_topic_count_ack = post("いや、昨日算定本を読んだのは十十回だけ")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1039_bare_count_state and game1039_suru_count_state and game1039_yatta_count_state and game1039_topic_count_state and game1039_object_topic_count_state and game1039_reduction_state
'''
new='''    and game1039_bare_count_state and game1039_suru_count_state and game1039_yatta_count_state and game1039_topic_count_state and game1039_object_counter_state and game1039_object_topic_count_state and game1039_reduction_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1039_topic_count_ack.startswith("すみません") and game1039_object_topic_count_ack.startswith("すみません") and game1039_reduction_ack.startswith("すみません") and game1039_unmatched_count_ack.startswith("すみません")
'''
new='''    and game1039_topic_count_ack.startswith("すみません") and game1039_object_counter_ack.startswith("すみません") and game1039_object_topic_count_ack.startswith("すみません") and game1039_reduction_ack.startswith("すみません") and game1039_unmatched_count_ack.startswith("すみません")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('counter fixture added')
