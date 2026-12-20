exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
'昨日算定本を2個買った','昨日算定本を二十個買った','昨日算定本を２個買った',
'昨日2個買った','昨日二十個買った','昨日２個買った',
'昨日茶を2杯飲んだ','昨日茶を二十杯飲んだ','昨日茶を２杯飲んだ',
'昨日計量作業を2時間確認した','昨日計量作業を二十時間確認した','昨日計量作業を２時間確認した',
'昨日2時間走った','昨日二十時間走った','昨日２時間走った']
for text in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 ans=post(text)
 print('\nW',text,'=>',ans)
 print('idx',dict(srv.experience_index))
 print('facts',dict(srv.knowledge_index))
server.shutdown()
