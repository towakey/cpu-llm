exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
print(post('昨日20メートル否測台に行かなかった'),dict(srv.experience_index))
print(post('昨日20メートル否測台に行かなかった？'))
print(post('否測台の経験は？'))
server.shutdown()
