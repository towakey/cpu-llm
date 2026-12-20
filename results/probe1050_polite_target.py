exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for base,c in [('昨日2時間記録映画を見ませんでした','いや、3時間見なかった'),('昨日2時間記録映画を見なかった','いや、3時間見ませんでした'),('昨日2時間記録映画を見ませんでした','いや、3時間見ました')]:
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+',c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
