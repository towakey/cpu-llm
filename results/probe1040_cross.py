exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for write,q in [('昨日検量珠を二十個買った','昨日検量珠を２０個買った？'),('昨日検量珠を２個買った','昨日検量珠を2個買った？'),('昨日二十分泳いだ','昨日２０分泳いだ？'),('昨日検査資料を２時間読んだ','昨日検査資料を2時間読んだ？')]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(write,post(write),q,post(q))
server.shutdown()
