exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv
writes=['昨日2時間否測台へ行かなかった','昨日2時間否測台行きませんでした','昨日母と2時間否測台行かなかった','昨日2時間泳がなかった','昨日十十時間否測台行かなかった','明日2時間否測台行かなかった']
for w in writes:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('W',w,post(w),dict(srv.experience_index),dict(srv.knowledge_index))
for target,corr in [('昨日2時間否測台行った','いや、2時間否測台行かなかった'),('昨日2時間否測台行かなかった','いや、3時間否測台行かなかった')]:
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 print('C',target,post(target),corr,post(corr),dict(srv.experience_index))
server.shutdown()
