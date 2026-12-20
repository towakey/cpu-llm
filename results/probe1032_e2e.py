exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
 ('昨日祖母と3回走った','いや、祖母と5回した','走りの経験は？'),
 ('昨日祖母と3回走った','いや、母と5回した','走りの経験は？'),
 ('昨日3回走った','いや、昨日5回やった','走りの経験は？'),
 ('昨日3回走った','いや、一昨日5回やった','走りの経験は？'),
 ('昨日3回算定票を割った','いや、5回やりました','算定票の経験は？'),
 ('昨日祖母と3回測光館に行った','いや、祖母と5回した','測光館の経験は？'),
]
for initial,corr,query in cases:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',initial,corr)
 for x in [initial,corr,query]:print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
