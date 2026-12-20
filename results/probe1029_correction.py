exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日3回確認した','いや、7回確認した','確認の経験は？','昨日7回確認した？']:
 print(repr(x),'=>',repr(post(x)))
print(dict(srv.experience_index))
server.shutdown()
