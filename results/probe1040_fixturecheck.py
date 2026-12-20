exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
seq=[
'昨日検量珠を二十個買った','昨日検量珠を買った？','検量珠の経験は？','いや、三十個買った','昨日検量珠を買った？',
'昨日検量珠を２個買った','昨日検量珠を買った？','いや、３個だけ','昨日検量珠を買った？',
'昨日二十分泳いだ','昨日泳いだ？','いや、３０分だけ','昨日泳いだ？',
'昨日検査資料を２時間読んだ','昨日検査資料を読んだ？','いや、３時間だけ','昨日検査資料を読んだ？',
'昨日検量茶を二十杯飲んだ','昨日検量茶を飲んだ？',
'昨日二十個買った','昨日２個買った','昨日二十冊本を読んだ']
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
for x in seq:
 print(x,post(x),dict(srv.experience_index),dict(srv.knowledge_index))
server.shutdown()
