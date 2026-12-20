exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日10回確認した','確認の経験は？','昨日確認した？','昨日10回確認した？']:
 print(repr(x),'=>',repr(post(x)))
print('index',dict(srv.experience_index))
srv.experience_index.clear();srv.memory_state=None
for x in ['点検票確認した','点検票の経験は？','点検票確認した？']:
 print(repr(x),'=>',repr(post(x)))
print('index2',dict(srv.experience_index))
srv.experience_index.clear();srv.memory_state=None
print('fullwidth',repr(post('２回確認した')),dict(srv.experience_index))
server.shutdown()
