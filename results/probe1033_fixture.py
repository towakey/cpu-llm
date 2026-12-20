exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
 [('昨日二十回走った',),('走りの経験は？',),('昨日二十回走った？',)],
 [('昨日二十回測量暗記した',),('いや、二十五回やった',),('測量暗記の経験は？',)],
 [('昨日二十回査収票を割った',),('査収票の経験は？',)],
 [('昨日二十回測距館に行った',),('測距館の経験は？',)],
 [('二十回測距館行った',),('測距館の経験は？',)],
 [('二十回やった',),('走りの経験は？',)],
 [('昨日二十回確認しなかった',),('確認の経験は？',)],
 [('２０回走った',),('走りの経験は？',)],
 [('十十回走った',),('走りの経験は？',)],
]
for conv in cases:
 srv.experience_index.clear();srv.memory_state=None
 print('\ncase')
 for xs in conv:
  x=xs[0];print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
print('parse neg',srv.parse_event_write('昨日二十回確認しなかった'))
print('parse fw',srv.parse_event_write('２０回走った'))
print('parse invalid',srv.parse_event_write('十十回走った'))
server.shutdown()
