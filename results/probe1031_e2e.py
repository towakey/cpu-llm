exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日3回走った','いや、5回やった','走りの経験は？']:
 print(repr(x),'=>',repr(post(x)))
print('corr index',dict(srv.experience_index))
for x in ['5回やった','昨日5回やった','母と5回やった','10回やりました','５回やった']:
 srv.experience_index.clear();srv.memory_state=None
 print('standalone',repr(x),'=>',repr(post(x)),dict(srv.experience_index))
server.shutdown()
