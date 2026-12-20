exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial in ['昨日二十回走った','昨日二十回確認した','昨日二十回計量暗記した','昨日二十回絵皿を割った','昨日二十回計測館に行った']:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',initial)
 print('write',repr(post(initial)),dict(srv.experience_index))
 topic=srv.topic_for_event(next(iter(next(iter([v for k,v in srv.experience_index.items() if not k.startswith('__')]),[])),'')) if False else ''
 for q in [initial+'？']:
  print(repr(q),'=>',repr(post(q)))
server.shutdown()
