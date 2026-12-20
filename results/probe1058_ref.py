exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日2時間映画を見なかった')
for q in ['昨日映画を見た？','昨日映画を見なかった？','昨日3時間映画を見なかった？']:
 print('object q',repr(q),post(q))
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日2時間泳がなかった')
for q in ['昨日泳いだ？','昨日泳がなかった？']:
 print('intrans q',repr(q),post(q))
server.shutdown()
