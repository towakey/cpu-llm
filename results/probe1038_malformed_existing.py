exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for target,corr in [('昨日20メートル泳いだ','いや、十十メートル泳いだ'),('昨日20メートル点検した','いや、十十メートル点検した'),('昨日補修紐を20メートル買った','いや、補修紐を十十メートル買った')]:
 srv.experience_index.clear();srv.memory_state=None
 print(target,post(target),corr,post(corr),dict(srv.experience_index))
server.shutdown()
