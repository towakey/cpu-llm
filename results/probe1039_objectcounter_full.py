exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
print(post('昨日算定本を2個買った'))
print(post('いや、十十個買った'))
print(dict(srv.experience_index),dict(srv.knowledge_index))
print('pcfw',srv.positive_correction_fallback_write('いや、十十個買った'),'parsecorr',srv.parse_event_correction('いや、十十個買った'))
server.shutdown()
