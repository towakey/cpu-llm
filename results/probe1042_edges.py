exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('明日二時間測時台行く',['明日2時間測時台行く？','明日２時間測時台行く？','明日二時間測時台行く？','明日3時間測時台行く？']),
('明日２時間測時台行く',['明日2時間測時台行く？','明日二時間測時台行く？','明日２時間測時台行く？']),
('明日母と2時間測時台行く',['明日2時間測時台行く？','明日測時台行く？']),
('明日2時間測時台行く',['明日2時間測時台行きますか？','明日2時間測時台に行く？','明日２時間測時台に行く？','明日二時間測時台に行く？','明日3時間測時台に行く？']),
]
for write,qs in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',write,post(write),dict(srv.experience_index))
 for q in qs:print('Q',q,'parse',srv.parse_future_yesno_plan_query(q),'resp',post(q))
print('\nGUARDS')
for q in ['24日何する？','明日2個牛乳買う？','明日2時間何する？','明日どこ行く？','明日測時台行く？']:
 print(q,srv.parse_future_yesno_plan_query(q))
server.shutdown()
