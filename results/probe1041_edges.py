exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('明日2時間観測台行く',['明日2時間観測台行く？','明日観測台行く？','観測台の経験は？']),
('昨日2時間観測台行かなかった',['昨日2時間観測台行かなかった？','昨日観測台行かなかった？','昨日2時間観測台行った？']),
('昨日二時間観測台行った',['昨日2時間観測台行った？','昨日２時間観測台行った？','昨日二時間観測台行った？']),
('昨日２時間観測台行った',['昨日2時間観測台行った？','昨日二時間観測台行った？','昨日２時間観測台行った？']),
]
for write,qs in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',write,post(write),dict(srv.experience_index))
 for q in qs:print('Q',q,post(q))
server.shutdown()
