exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for write in ['昨日20メートル確認した','昨日二十メートル確認した','昨日２０メートル確認した']:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',write)
 for x in [write,write+'？','昨日確認した？','確認の経験は？']:print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
