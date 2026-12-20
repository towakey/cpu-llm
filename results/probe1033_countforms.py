exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for corr in ['いや、走ったのは十五回だけ','いや、十五回だけ','いや、そのうち五回分は違う']:
 srv.experience_index.clear();srv.memory_state=None
 post('昨日二十回走った')
 print(repr(corr),'=>',repr(post(corr)),repr(post('走りの経験は？')),dict(srv.experience_index))
server.shutdown()
