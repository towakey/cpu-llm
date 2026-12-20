exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('昨日2時間観測台に行った',['昨日2時間観測台に行った？','昨日観測台に行った？','観測台の経験は？','昨日２時間観測台に行った？','昨日3時間観測台に行った？']),
('昨日2時間観測台行った',['昨日2時間観測台行った？','昨日観測台行った？','観測台の経験は？']),
]
for write,qs in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',write,post(write),dict(srv.experience_index))
 for q in qs: print('Q',q,post(q))
for corr in ['いや、3時間だけ','いや、3時間観測台行った','いや、３時間だけ']:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nCbase',post('昨日2時間観測台に行った'),corr,post(corr),dict(srv.experience_index))
server.shutdown()
