exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial in ['昨日3回走った','昨日3回計量暗記した','昨日3回絵皿を割った','昨日3回計測館に行った']:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',initial)
 for x in [initial,'いや、5回だけ','確認の経験は？','走りの経験は？','計量暗記の経験は？','絵皿の経験は？','計測館の経験は？']:
  r=post(x)
  if not r.startswith('すみません'): print(repr(x),'=>',repr(r))
 print(dict(srv.experience_index))
server.shutdown()
