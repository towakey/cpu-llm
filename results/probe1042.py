exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
post('明日2時間測時台行く')
for q in ['明日2時間測時台行く？','明日２時間測時台行く？','明日二時間測時台行く？','明日二十時間測時台行く？','明日3時間測時台行く？','明日測時台行く？','明日2時間測時台に行く？']:
 print(q,'parse',srv.parse_future_yesno_plan_query(q),'resp',post(q))
for w in ['明日20メートル測時台行く','明日2回測時台行く']:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('\nW',w,post(w),dict(srv.experience_index))
 for q in [w+'？',w.replace('20メートル','２０メートル').replace('2回','２回')+'？','明日測時台行く？']:
  print(q,'parse',srv.parse_future_yesno_plan_query(q),'resp',post(q))
server.shutdown()
