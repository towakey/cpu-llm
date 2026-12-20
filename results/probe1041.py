exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
cases=[
'昨日2時間観測台に行った','昨日2時間観測台行った','昨日二時間観測台行った','昨日二十時間観測台行った','昨日２時間観測台行った',
'明日2時間観測台行く','昨日2時間観測台へ行った','昨日母と2時間観測台行った','昨日30分観測台行った']
for text in cases:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 ans=post(text)
 print('\nW',text,'=>',ans)
 print('idx',dict(srv.experience_index))
server.shutdown()
