exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for target,corr in [('昨日計量作業を20メートルした','いや、十十メートルした'),('昨日計量作業を20メートルした','いや、25メートルした')]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(target,post(target),corr,post(corr),dict(srv.experience_index))
server.shutdown()
