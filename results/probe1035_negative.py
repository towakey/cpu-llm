exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for initial,queries in [
 ('昨日二十メートル泳がなかった',['昨日二十メートル泳がなかった？','昨日二十メートル泳いだ？','昨日泳がなかった？','昨日二十五メートル泳がなかった？','泳ぎの経験は？']),
 ('昨日20メートル泳がなかった',['昨日二十メートル泳がなかった？','昨日20メートル泳がなかった？']),
]:
 srv.experience_index.clear();srv.memory_state=None
 print('\n',initial,repr(post(initial)),dict(srv.experience_index))
 for q in queries:print(repr(q),'=>',repr(post(q)))
server.shutdown()
