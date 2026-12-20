exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for c in ['いや、2時間見た','いや、2時間立体映画を見た','いや、立体映画を2時間見た']:
 srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間立体映画を見なかった');print(c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
