exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日20メートル観測台行った','いや、十十メートル観測台行った','観測台の経験は？']:
 print(x,repr(post(x)))
print(dict(srv.experience_index))
server.shutdown()
