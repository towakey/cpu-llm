exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('昨日2時間測時台行かなかった',['昨日2時間測時台行かなかった？','昨日２時間測時台行かなかった？','昨日二時間測時台行かなかった？','昨日3時間測時台行かなかった？','昨日2時間測時台行った？','昨日3時間測時台行った？','昨日測時台行った？','測時台行かなかった？','測時台の経験は？']),
('昨日二時間測時台行かなかった',['昨日2時間測時台行かなかった？','昨日２時間測時台行かなかった？','昨日二時間測時台行かなかった？']),
('昨日２時間測時台行かなかった',['昨日2時間測時台行かなかった？','昨日二時間測時台行かなかった？','昨日２時間測時台行かなかった？']),
]
for write,qs in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',write,post(write),dict(srv.experience_index))
 for q in qs:print('Q',q,post(q))
for target,corr in [
('昨日2時間測時台行かなかった','いや、3時間測時台行かなかった'),
('昨日2時間測時台行かなかった','いや、3時間だけ'),
('昨日2時間測時台行った','いや、2時間測時台行かなかった'),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nC',target,post(target),corr,post(corr),dict(srv.experience_index),dict(srv.knowledge_index))
server.shutdown()
