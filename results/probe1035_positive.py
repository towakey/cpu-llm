exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for write,queries in [
 ('昨日二十メートル泳いだ',['昨日二十メートル泳いだ？','昨日泳いだ？','泳ぎの経験は？','昨日二十メートル走った？']),
 ('昨日百センチ走った',['昨日百センチ走った？','昨日走った？','走りの経験は？']),
 ('昨日補修紐を二十メートル買った',['昨日補修紐を二十メートル買った？','昨日補修紐を買った？','補修紐の経験は？']),
 ('昨日二十メートル測量館に行った',['昨日二十メートル測量館に行った？','昨日測量館に行った？','測量館の経験は？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',write,repr(post(write)),dict(srv.experience_index))
 for q in queries:print(repr(q),'=>',repr(post(q)))
server.shutdown()
