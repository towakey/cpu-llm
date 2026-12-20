exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for write,qs in [('25日前パン屋行かなかった',['行った？','パン屋行った？','パン屋行かなかった？','パン屋の経験は？']),('昨日20メートル観測塔行かなかった',['行った？','観測塔行った？','観測塔の経験は？'])]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('W',write,post(write),dict(srv.experience_index))
 for q in qs: print(q,post(q))
server.shutdown()
