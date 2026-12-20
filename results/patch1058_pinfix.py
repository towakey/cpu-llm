from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
# count negatives stay rejected; duration suru pins move to coverage in #1058
old='''numeric_quantity_negative_rejected = all(
    srv.parse_event_write(text) is None
    for text in ("昨日2回画集を見なかった", "昨日2時間筆写しなかった", "昨日3分間筆写しなかった", "昨日1時間半筆写しなかった", "昨日2回水族館に行かなかった")
)'''
new='''# duration suru negatives (`2時間筆写しなかった`) are coverage since #1058; count stays rejected
numeric_quantity_negative_rejected = all(
    srv.parse_event_write(text) is None
    for text in ("昨日2回画集を見なかった", "昨日2回水族館に行かなかった")
)'''
assert s.count(old)==1
s=s.replace(old,new,1)
# game1049 suru pin flips to coverage (intentional cross-pin update, #1058 owns the full matrix)
old2='''game1049_suru_ack = post("昨日2時間確認しなかった")
game1049_suru_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []'''
new2='''game1049_suru_ack = post("昨日2時間確認しなかった")
game1049_suru_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='''and game1049_count_ack.startswith("すみません") and game1049_malformed_ack.startswith("すみません") and game1049_future_ack.startswith("すみません") and game1049_attributive_ack.startswith("すみません") and game1049_duplicate_ack.startswith("すみません") and game1049_wodrop_ack.startswith("すみません") and game1049_suru_ack.startswith("すみません")'''
new3='''and game1049_count_ack.startswith("すみません") and game1049_malformed_ack.startswith("すみません") and game1049_future_ack.startswith("すみません") and game1049_attributive_ack.startswith("すみません") and game1049_duplicate_ack.startswith("すみません") and game1049_wodrop_ack.startswith("すみません") and game1049_suru_ack == "はい。"'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('pinfix1058 applied')
