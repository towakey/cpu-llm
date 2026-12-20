exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
post('昨日二十メートル泳いだ')
for q in ['昨日20メートル泳いだ？','昨日二十メートル泳いだ？','昨日25メートル泳いだ？','昨日二十五メートル泳いだ？']:
 print(repr(q),'=>',repr(post(q)))
srv.experience_index.clear();srv.memory_state=None
post('昨日20メートル泳いだ')
print('ascii write / kanji query',repr(post('昨日二十メートル泳いだ？')))
server.shutdown()
