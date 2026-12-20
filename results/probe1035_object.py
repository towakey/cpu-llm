exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日補修紐を二十メートル買った','昨日補修紐を二十メートル買った？','昨日補修紐を買った？','補修紐の経験は？','昨日二十メートル買った？']:
 print(repr(x),'=>',repr(post(x)))
print(dict(srv.experience_index))
server.shutdown()
