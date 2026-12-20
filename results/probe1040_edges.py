exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('昨日算定本を2個買った','いや、３個買った'),
('昨日算定本を二十個買った','いや、３０個だけ'),
('昨日算定本を２個買った','いや、三十個だけ'),
('昨日2時間走った','いや、３時間だけ'),
('昨日2時間走った','いや、二十時間だけ'),
('昨日2時間走った','いや、十十時間走った'),
('昨日算定本を2個買った','いや、十十個買った'),
]
for target,corr in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\n',target,post(target),corr,post(corr),dict(srv.experience_index),dict(srv.knowledge_index))
server.shutdown()
