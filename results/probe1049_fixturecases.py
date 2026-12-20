exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
srv.experience_index.clear();srv.knowledge_index.clear();print('write',post('昨日2時間立体映画を見なかった'))
for q in ['昨日2時間立体映画を見た？','昨日立体映画を見た？']:
 print(q,post(q))
srv.experience_index.clear();srv.knowledge_index.clear();print('write',post('昨日二時間立体映画を見なかった'))
for q in ['昨日立体映画を2時間見た？','昨日立体映画を２時間見た？','昨日立体映画を3時間見なかった？']:
 print(q,post(q))
server.shutdown()
