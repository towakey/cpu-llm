exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr,q in [
 ('昨日２回走った','いや、３回した','走りの経験は？'),
 ('昨日２回走った','いや、３回だけ','走りの経験は？'),
 ('昨日２回走った','いや、３回走った','走りの経験は？'),
 ('昨日２回確認した','いや、３回確認した','確認の経験は？'),
 ('昨日２回査収票を割った','いや、査収票を３回割った','査収票の経験は？'),
 ('昨日２回測距館に行った','いや、３回行った','測距館の経験は？'),
 ('昨日2回走った','いや、３回した','走りの経験は？'),
 ('昨日２回走った','いや、3回した','走りの経験は？'),
]:
 srv.experience_index.clear();srv.memory_state=None
 print(initial,corr,repr(post(initial)),repr(post(corr)),repr(post(q)),dict(srv.experience_index))
server.shutdown()
