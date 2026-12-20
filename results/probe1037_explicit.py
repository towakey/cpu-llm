exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日20メートル測量塔に行った','昨日20メートル測量塔に行った？','昨日測量塔に行った？','測量塔の経験は？','いや、25メートル測量塔に行った','測量塔の経験は？']:
 print(repr(x),'=>',repr(post(x)))
print(dict(srv.experience_index))
server.shutdown()
