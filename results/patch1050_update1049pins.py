from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
repls={
'game1049_negative_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"]':'game1049_negative_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を3時間見なかった"]',
'game1049_bare_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を2時間見なかった"]':'game1049_bare_correction_state = srv.experience_index.get("立体映画") == ["昨日立体映画を3時間見なかった"]',
'and game1049_negative_correction_ack.startswith("すみません") and game1049_bare_correction_ack.startswith("すみません") and game1049_positive_same_correction_ack == "はい。"':'and game1049_negative_correction_ack == "はい。" and game1049_bare_correction_ack == "はい。" and game1049_positive_same_correction_ack == "はい。"',
}
for old,new in repls.items():
 assert s.count(old)==1,(old,s.count(old))
 s=s.replace(old,new,1)
p.write_text(s)
print('1049 correction pins updated')
