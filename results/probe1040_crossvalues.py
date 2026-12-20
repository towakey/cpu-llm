exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
for write,qs in [('昨日検量珠を二十個買った',['昨日検量珠を2個買った？','昨日検量珠を２０個買った？','昨日検量珠を買った？']),('昨日検査資料を２時間読んだ',['昨日検査資料を3時間読んだ？','昨日検査資料を2時間読んだ？','昨日検査資料を読んだ？'])]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print(write,post(write))
 for q in qs:print(q,post(q))
server.shutdown()
