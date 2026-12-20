exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,corr,queries in [
 ('昨日3回走った','いや、5回した',['走りの経験は？','昨日5回走った？']),
 ('昨日3回計量暗記した','いや、5回した',['計量暗記の経験は？','昨日5回計量暗記した？']),
 ('昨日3回絵皿を割った','いや、5回した',['絵皿の経験は？','昨日絵皿を5回割った？']),
 ('昨日3回計測館に行った','いや、5回した',['計測館の経験は？','昨日計測館に5回行った？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\ncase',initial,corr)
 for x in [initial,corr]+queries:
  print(repr(x),'=>',repr(post(x)))
 print('index',dict(srv.experience_index))
srv.experience_index.clear();srv.memory_state=None
for x in ['5回した','昨日5回した','母と5回した','5回しました']:
 srv.experience_index.clear();srv.memory_state=None
 print('standalone',repr(x),'=>',repr(post(x)),dict(srv.experience_index))
server.shutdown()
