exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr,q in [('昨日二十メートル泳いだ','いや、二十五メートル泳いだ','泳ぎの経験は？'),('昨日二十時間確認した','いや、二十五時間した','確認の経験は？')]:
 srv.experience_index.clear();srv.memory_state=None
 print(initial,corr,repr(post(initial)),repr(post(corr)),repr(post(q)),dict(srv.experience_index))
server.shutdown()
