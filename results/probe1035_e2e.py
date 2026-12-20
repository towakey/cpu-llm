exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for x,q in [('昨日二十メートル泳いだ','泳ぎの経験は？'),('昨日二十メートル補修紐を買った','補修紐の経験は？'),('昨日二十メートル泳がなかった','泳ぎの経験は？'),('昨日二十五メートル泳いだ','泳ぎの経験は？')]:
 srv.experience_index.clear();srv.memory_state=None
 print(repr(x),repr(post(x)),dict(srv.experience_index),repr(post(q)))
server.shutdown()
