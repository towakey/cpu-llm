exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for corr in ['いや、5回した','いや、5回しました','いや、昨日5回した','いや、母と5回した','いや、5回だけ','いや、3時間した']:
 srv.experience_index.clear();srv.memory_state=None
 post('昨日3回走った')
 print(repr(corr),'=>',repr(post(corr)),'recall',repr(post('走りの経験は？')),dict(srv.experience_index))
srv.experience_index.clear();srv.memory_state=None
for x in ['いや、昨日5回した','いや、母と5回した']:
 print('standalone correction',x,repr(post(x)),dict(srv.experience_index))
server.shutdown()
