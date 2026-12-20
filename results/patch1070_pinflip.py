from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
flips=[
 ('game1053_count_remove_state = srv.experience_index.get("笑い") == ["昨日3回笑った", "笑った"]',
  '#1070 count removal開通済み: junk duplicate `笑った` は書かれず count=1 reset(#1043 precedentの意図的flip)\ngame1053_count_remove_state = srv.experience_index.get("笑い") == ["昨日3回笑った"] and srv.experience_index.get("__counts__", {}).get("昨日3回笑った") == 1'),
 ('game1054_count_remove_state = srv.experience_index.get("長編映画") == ["昨日長編映画を3回見た"] and srv.experience_index.get("見") == ["見た"]',
  '#1070 count removal開通済み: junk `見` topic event は書かれず count=1 reset(#1043 precedentの意図的flip)\ngame1054_count_remove_state = srv.experience_index.get("長編映画") == ["昨日長編映画を3回見た"] and srv.experience_index.get("__counts__", {}).get("昨日長編映画を3回見た") == 1 and not srv.experience_index.get("見")'),
 ('game1055_count_remove_state = srv.experience_index.get("測光所") == ["昨日3回測光所に行った", "測光所に行った"]',
  '#1070 count removal開通済み: junk duplicate `測光所に行った` は書かれず count=1 reset(#1043 precedentの意図的flip)\ngame1055_count_remove_state = srv.experience_index.get("測光所") == ["昨日3回測光所に行った"] and srv.experience_index.get("__counts__", {}).get("昨日3回測光所に行った") == 1'),
 ('game1057_count_remove_state = srv.experience_index.get("確認") == ["昨日3回確認した", "確認した"]',
  '#1070 count removal開通済み: junk duplicate `確認した` は書かれず count=1 reset(#1043 precedentの意図的flip)\ngame1057_count_remove_state = srv.experience_index.get("確認") == ["昨日3回確認した"] and srv.experience_index.get("__counts__", {}).get("昨日3回確認した") == 1'),
]
for old,new in flips:
 assert s.count(old)==1,old[:60]
 s=s.replace(old,new,1)
p.write_text(s)
print('pinflips applied')
