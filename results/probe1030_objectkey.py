exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
print('write',post('昨日3回陶器皿を割った'))
print(dict(srv.experience_index))
for k,v in srv.experience_index.items():print(repr(k),repr(v))
server.shutdown()
