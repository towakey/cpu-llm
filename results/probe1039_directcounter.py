exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for text in ['十十個買った','昨日十十個買った','昨日二十個買った']:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(text,post(text),dict(srv.experience_index))
server.shutdown()
