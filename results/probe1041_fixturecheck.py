exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
seq=[
'昨日2時間測時台行った','昨日2時間測時台行った？','昨日測時台行った？','昨日2時間測時台に行った？','測時台の経験は？','明日2時間測時台行く','明日測時台行く？','明日2時間測時台行く？','昨日2時間測時台行かなかった']
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
for x in seq:print(x,post(x),dict(srv.experience_index))
for target,corr in [
('昨日2時間測時台行った','いや、3時間測時台行った'),
('昨日2時間測時台に行った','いや、3時間測時台に行った'),
('昨日２時間測時台行った','いや、３時間だけ'),
('昨日母と2時間測時台行った','いや、3時間だけ'),
('昨日2時間観時塔へ行った','いや、3時間観時塔へ行った'),
('昨日2回測時台行った','いや、3時間測時台行った'),
('昨日2時間測時台行った','いや、十十時間測時台行った'),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nC',target,post(target),corr,post(corr),dict(srv.experience_index),dict(srv.knowledge_index))
server.shutdown()
