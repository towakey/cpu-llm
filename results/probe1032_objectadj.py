exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.memory_state=None
for x in ['昨日祖母と3回算定票を割った','いや、祖母と5回やりました','算定票の経験は？']:
 print(repr(x),'=>',repr(post(x)))
print(dict(srv.experience_index))
server.shutdown()
