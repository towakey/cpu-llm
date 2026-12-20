exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for corr in ['いや、泳いだのは十十回だけ','いや、泳いだのは5回だけ','いや、映画を見たのは十十回だけ','いや、映画を見たのは5回だけ']:
 srv.experience_index.clear();srv.memory_state=None
 before=dict(srv.knowledge_index) if hasattr(srv,'knowledge_index') else {}
 print(corr,post(corr),'knowledge_delta',{k:v for k,v in srv.knowledge_index.items() if k not in before} if hasattr(srv,'knowledge_index') else '?')
server.shutdown()
