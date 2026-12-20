exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for corr in ['いや、十十メートルだけ','いや、十十メートルだった','いや、十十回だけ']:
 srv.experience_index.clear();srv.memory_state=None
 print('w',post('昨日20メートル泳いだ'),corr,post(corr),dict(srv.experience_index))
server.shutdown()
