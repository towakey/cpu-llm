exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for x in ['十十メートル泳いだ','昨日0メートル泳いだ','昨日二十メートル泳いだ','昨日二十メートル泳がなかった']:
 srv.experience_index.clear();srv.memory_state=None
 print(x,repr(post(x)),dict(srv.experience_index))
server.shutdown()
