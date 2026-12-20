exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for corr in ['いや、十十個だけ','いや、十十個だった','いや、十十個買った','いや、二十個だけ']:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(corr,post('昨日算定本を2個買った'),post(corr),srv.experience_index.get('算定本'),dict(srv.knowledge_index))
server.shutdown()
