from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''game1039_reset()
post("昨日算定本を2個買った")
'''
new='''game1039_reset()
game1039_direct_counter_ack = post("昨日十十個買った")
game1039_direct_counter_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1039_reset()
post("昨日算定本を2個買った")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1039_bare_count_state and game1039_suru_count_state and game1039_yatta_count_state and game1039_topic_count_state and game1039_object_counter_state and game1039_object_topic_count_state and game1039_reduction_state
'''
new='''    and game1039_bare_count_state and game1039_suru_count_state and game1039_yatta_count_state and game1039_topic_count_state and game1039_direct_counter_state and game1039_object_counter_state and game1039_object_topic_count_state and game1039_reduction_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1039_topic_count_ack.startswith("すみません") and game1039_object_counter_ack.startswith("すみません") and game1039_object_topic_count_ack.startswith("すみません") and game1039_reduction_ack.startswith("すみません") and game1039_unmatched_count_ack.startswith("すみません")
'''
new='''    and game1039_topic_count_ack.startswith("すみません") and game1039_direct_counter_ack.startswith("すみません") and game1039_object_counter_ack.startswith("すみません") and game1039_object_topic_count_ack.startswith("すみません") and game1039_reduction_ack.startswith("すみません") and game1039_unmatched_count_ack.startswith("すみません")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('direct malformed counter fixture added')
