exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
writes=['昨日測時台行かなかった','昨日測時台に行かなかった','昨日2時間測時台行かなかった','昨日2時間測時台に行かなかった','昨日二時間測時台行かなかった','昨日２時間測時台行かなかった','昨日母と2時間測時台行かなかった','昨日30分測時台行かなかった','昨日20メートル測時台行かなかった','昨日2回測時台行かなかった']
for w in writes:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',w,post(w),dict(srv.experience_index),dict(srv.knowledge_index))
 for q in [w+'？','昨日測時台行かなかった？','昨日測時台行った？','測時台の経験は？']:
  print('Q',q,post(q))
server.shutdown()
