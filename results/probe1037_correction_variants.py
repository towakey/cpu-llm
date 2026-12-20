exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for corr in ['いや、25メートルだけ','いや、25メートル行った','いや、25メートル測量塔に行った','いや、25メートル歩いた']:
 srv.experience_index.clear();srv.memory_state=None
 print(corr)
 for x in ['昨日20メートル測量塔に行った',corr,'測量塔の経験は？']:print(x,repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
