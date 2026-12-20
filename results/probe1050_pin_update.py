exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for c in ['いや、3時間立体映画を見なかった','いや、3時間だけ']:
 srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間立体映画を見なかった');print(c,post(c),srv.experience_index.get('立体映画'))
server.shutdown()
