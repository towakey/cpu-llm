exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('昨日算定本を2個買った','いや、3個買った'),
('昨日算定本を2個買った','いや、二十個買った'),
('昨日算定本を二十個買った','いや、3個買った'),
('昨日算定本を二十個買った','いや、三十個買った'),
('昨日2時間走った','いや、3時間走った'),
('昨日2時間走った','いや、二十時間走った'),
('昨日二十時間走った','いや、三十時間走った'),
]
for target,corr in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\n',target,post(target),corr,post(corr),dict(srv.experience_index))
server.shutdown()
