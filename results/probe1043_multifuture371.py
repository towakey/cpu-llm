exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
print(post('371日後組曲を聴く'))
print(post('そして序曲を聴く。そして夜曲を聴く'))
srv.memory_state=None
print('q',repr(post('371日後は何をする？')))
print(dict(srv.experience_index))
server.shutdown()
