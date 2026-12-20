exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日２回走った','昨日２回走った？','昨日2回走った？','走りの経験は？']:
 print(repr(x),'=>',repr(post(x)))
server.shutdown()
