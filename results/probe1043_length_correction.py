exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for first in ['昨日20メートル否測台に行かなかった','昨日20メートル否測台行かなかった']:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('w',post(first),dict(srv.experience_index))
 print('c',post('いや、30メートル否測台行かなかった'),dict(srv.experience_index))
server.shutdown()
