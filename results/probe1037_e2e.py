exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for write,queries in [
 ('昨日20メートル測量塔行った',['昨日20メートル測量塔行った？','昨日20メートル測量塔に行った？','昨日測量塔行った？','測量塔の経験は？']),
 ('昨日二十メートル測量塔行った',['昨日20メートル測量塔行った？','測量塔の経験は？']),
 ('明日20メートル測量塔行く',['明日20メートル測量塔行く？','明日測量塔行く？','測量塔の経験は？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',write)
 for x in [write]+queries:print(repr(x),'=>',repr(post(x)))
 print(dict(srv.experience_index))
server.shutdown()
