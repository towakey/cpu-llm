exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for target,corr in [
('昨日算定本を2回読んだ','いや、算定本を読んだのは5回だけ'),
('昨日2回測点検した','いや、測点検したのは5回だけ'),
('昨日2回計測台行った','いや、計測台に行ったのは5回だけ'),
('昨日2回泳いだ','いや、泳いだのは5回だけ'),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(target,post(target),corr,post(corr),srv.experience_index.get('__counts__'),dict(srv.knowledge_index))
server.shutdown()
