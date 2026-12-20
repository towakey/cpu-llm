exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr,q in [
 ('昨日二十メートル泳いだ','いや、二十五メートル泳いだ','泳ぎの経験は？'),
 ('昨日二十メートル泳いだ','いや、二十五メートルだけ','泳ぎの経験は？'),
 ('昨日補修紐を二十メートル買った','いや、二十五メートル買った','補修紐の経験は？'),
 ('昨日二十メートル泳いだ','いや、20メートル泳いだ','泳ぎの経験は？'),
 ('昨日20メートル泳いだ','いや、二十五メートル泳いだ','泳ぎの経験は？'),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',initial,corr)
 for x in [initial,corr,q]:print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
