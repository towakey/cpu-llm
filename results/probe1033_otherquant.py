exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for write,queries in [
 ('昨日二十メートル泳いだ',['昨日二十メートル泳いだ？','泳ぎの経験は？','昨日泳いだ？']),
 ('昨日二十時間走った',['昨日二十時間走った？','走りの経験は？','昨日走った？']),
 ('昨日二十個買った',['昨日二十個買った？','買いの経験は？','昨日買った？']),
 ('昨日二十個査収票を買った',['昨日二十個査収票を買った？','査収票の経験は？','昨日査収票を買った？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',write,repr(post(write)),dict(srv.experience_index))
 for q in queries: print(repr(q),'=>',repr(post(q)))
server.shutdown()
