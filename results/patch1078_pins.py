from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
# game996: companion indexing は意図的design——友達と映画の不分裂はobject-listとして splitしないこと
# が本質で、companion keyとしてindexされるのは#1078の正しい開通。#1043 precedentの意図的flip
old='    and srv.event_compound_topics("友達と映画を見た") == []'
new='    and srv.event_compound_topics("友達と映画を見た") == ["友達"]  # #1078でcompanion compound-index開通: 意図的flip(object-listとしては不分裂を維持)'
assert s.count(old)==1
s=s.replace(old,new,1)
# movement_extended_negative: companion indexingで先行fixtureの友達eventが友達keyに乗るため
# recallは複数eventを返す。polarity検証(negative echo存在+positive不在)は維持しつつexact equalityを解体
old2='    "movement_extended_negative_query_exact": movement_extended_negative_query == "142日前友達に会わなかった。",'
new2='    "movement_extended_negative_query_exact": "142日前友達に会わなかった" in movement_extended_negative_query and "142日前友達に会った。" not in movement_extended_negative_query,'
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('pins updated')
