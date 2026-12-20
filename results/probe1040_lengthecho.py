exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
print(post('昨日20メートル泳いだ'))
for q in ['昨日20メートル泳いだ？','昨日二十メートル泳いだ？','昨日50メートル泳いだ？']:
 print(q,post(q))
server.shutdown()
