exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日20メートル点検した','昨日20メートル点検した？','昨日点検した？','点検の経験は？','昨日20メートル確認した','確認の経験は？']:
 print(repr(x),'=>',repr(post(x)))
print(dict(srv.experience_index))
server.shutdown()
