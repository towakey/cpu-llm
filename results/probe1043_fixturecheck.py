exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
seq=['昨日2時間否測台行かなかった','昨日2時間否測台行かなかった？','昨日2時間否測台に行かなかった？','昨日２時間否測台行かなかった？','昨日二時間否測台行かなかった？','昨日3時間否測台行かなかった？','昨日2時間否測台行った？','昨日3時間否測台行った？','昨日否測台行った？','昨日否測台行かなかった？','否測台の経験は？']
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
for x in seq:print(x,post(x),dict(srv.experience_index))
for write,qs in [
('昨日二時間否測台行かなかった',['昨日2時間否測台行かなかった？','昨日２時間否測台行かなかった？']),
('昨日２時間否測台行かなかった',['昨日2時間否測台行かなかった？','昨日二時間否測台行かなかった？']),
('昨日母と2時間否測台行かなかった',['昨日母と2時間否測台行かなかった？','否測台の経験は？']),
('昨日2時間否測台へ行かなかった',['昨日2時間否測台へ行かなかった？','否測台の経験は？']),
('昨日2時間否測台行きませんでした',['昨日2時間否測台行きませんでした？','昨日2時間否測台行かなかった？']),
('昨日否測台行かなかった',['否測台の経験は？','昨日否測台行かなかった？']),
('昨日20メートル否測台行かなかった',['否測台の経験は？','昨日20メートル否測台行かなかった？']),
]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',write,post(write),dict(srv.experience_index))
 for q in qs:print(q,post(q))
server.shutdown()
