exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for c in ['いや、見た','いや、記録映画を見た','いや、母と見た']:
 srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間記録映画を見なかった');print(c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
