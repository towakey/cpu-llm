exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['明日20メートル測量塔に行く','明日20メートル測量塔に行く？','明日測量塔に行く？','測量塔の経験は？']:
 print(x,repr(post(x)))
print(dict(srv.experience_index))
server.shutdown()
