exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for x in ['昨日十十メートル泳がなかった','明日十十メートル泳ぐ']:
 srv.experience_index.clear();srv.memory_state=None
 print(x,repr(post(x)),dict(srv.experience_index))
server.shutdown()
