exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('昨日算定本を2個買った','いや、２個買った'),
('昨日算定本を２個買った','いや、２０個買った'),
('昨日算定本を2個買った','いや、２個だけ'),
('昨日2時間走った','いや、２時間走った'),
]
for target,corr in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\n',target,post(target),corr,post(corr),dict(srv.experience_index))
server.shutdown()
