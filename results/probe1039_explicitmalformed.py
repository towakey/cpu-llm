exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for target,corr in [
('昨日2回泳いだ','いや、昨日泳いだのは十十回だけ'),
('昨日算定本を2回読んだ','いや、昨日算定本を読んだのは十十回だけ'),
('昨日2回測点検した','いや、昨日測点検したのは十十回だけ'),
('昨日2回計測台行った','いや、昨日計測台に行ったのは十十回だけ'),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(corr,post(target),post(corr),srv.experience_index.get('__counts__'),dict(srv.knowledge_index))
server.shutdown()
