exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
('昨日算定本を2個買った',['昨日算定本を2個買った？','昨日算定本を二十個買った？','昨日算定本を２個買った？','昨日算定本を買った？','算定本買った？']),
('昨日算定本を二十個買った',['昨日算定本を二十個買った？','昨日算定本を2個買った？','昨日算定本を２個買った？','昨日算定本を買った？','算定本買った？']),
('昨日算定本を２個買った',['昨日算定本を２個買った？','昨日算定本を2個買った？','昨日算定本を二十個買った？','昨日算定本を買った？','算定本買った？']),
('昨日2時間走った',['昨日2時間走った？','昨日二十時間走った？','昨日２時間走った？','昨日走った？','走った？']),
]
for write,qs in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',write,post(write),dict(srv.experience_index))
 for q in qs: print('Q',q,post(q))
server.shutdown()
