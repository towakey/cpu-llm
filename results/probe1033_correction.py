exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr,query in [
 ('昨日二十回走った','いや、二十五回した','走りの経験は？'),
 ('昨日二十回確認した','いや、二十五回確認した','確認の経験は？'),
 ('昨日二十回計量暗記した','いや、二十五回やった','計量暗記の経験は？'),
 ('昨日二十回絵皿を割った','いや、絵皿を二十五回割った','絵皿の経験は？'),
 ('昨日二十回計測館に行った','いや、二十五回行った','計測館の経験は？'),
 ('昨日二十回走った','走ったのは十五回だけ','走りの経験は？'),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',initial,corr)
 for x in [initial,corr,query]:print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
