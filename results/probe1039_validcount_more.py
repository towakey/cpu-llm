exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for target,corr in [
('昨日2回泳いだ','いや、昨日泳いだのは5回だけ'),
('昨日算定本を2回読んだ','いや、昨日算定本を読んだのは5回だけ'),
('昨日2回測点検した','いや、昨日測点検したのは5回だけ'),
('昨日2回泳いだ','いや、5回泳いだ'),
('昨日算定本を2回読んだ','いや、5回読んだ'),
('昨日2回測点検した','いや、5回測点検した'),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(corr,post(target),post(corr),srv.experience_index.get('__counts__'))
server.shutdown()
