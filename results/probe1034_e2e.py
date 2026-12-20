exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=['２回走った','２０回走った','昨日２回走った','２回確認した','２０回確認した','２回やった','昨日２回査収票を割った','昨日２０回査収票を割った','昨日２回測距館に行った','２回測距館行った','いや、２回した','いや、２０回だけ']
for x in cases:
 srv.experience_index.clear();srv.memory_state=None
 print(repr(x),'parse',srv.parse_event_write(x),'corr',srv.parse_event_correction(x) if x.startswith('いや') else '')
 print(' post',repr(post(x)),'idx',dict(srv.experience_index))
 if srv.experience_index:
  topic=next((k for k in srv.experience_index if not k.startswith('__')),None)
  if topic: print(' recall',repr(post(topic+'の経験は？')))
server.shutdown()
