exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr in [
 ('昨日祖母と駅で3回走った','いや、祖母と駅で5回した'),
 ('昨日祖母と駅で3回走った','いや、駅で祖母と5回した'),
 ('昨日祖母と走った','いや、祖母と5回した'),
 ('昨日3回走った','いや、5回した'),
]:
 srv.experience_index.clear();srv.memory_state=None
 post(initial)
 print(repr(initial),repr(corr),'=>',repr(post(corr)),repr(post('走りの経験は？')),dict(srv.experience_index))
server.shutdown()
