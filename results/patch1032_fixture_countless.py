from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''srv.experience_index.clear()
post("昨日3回走った")
game1032_time_ack = post("いや、昨日5回やった")
'''
new='''srv.experience_index.clear()
post("昨日祖母と走った")
game1032_countless_ack = post("いや、祖母と5回した")
game1032_countless_recall = post("走りの経験は？")
game1032_countless_state = srv.experience_index.get("走り") == ["昨日祖母と走った"] and srv.experience_index.get("__counts__", {}).get("昨日祖母と走った") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日3回走った")
game1032_time_ack = post("いや、昨日5回やった")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    game1032_adjunct_state and game1032_mismatch_state and game1032_time_state and game1032_wrong_time_state
    and game1032_object_state and game1032_movement_state and game1032_standalone_state
    and game1032_adjunct_ack == "はい。" and game1032_adjunct_recall == "昨日祖母と5回走った。"
    and game1032_mismatch_ack.startswith("すみません") and game1032_mismatch_recall == "昨日祖母と3回走った。"
'''
new='''    game1032_adjunct_state and game1032_mismatch_state and game1032_countless_state and game1032_time_state and game1032_wrong_time_state
    and game1032_object_state and game1032_movement_state and game1032_standalone_state
    and game1032_adjunct_ack == "はい。" and game1032_adjunct_recall == "昨日祖母と5回走った。"
    and game1032_mismatch_ack.startswith("すみません") and game1032_mismatch_recall == "昨日祖母と3回走った。"
    and game1032_countless_ack == "はい。" and game1032_countless_recall == "昨日祖母と5回走った。"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture countless case added')
