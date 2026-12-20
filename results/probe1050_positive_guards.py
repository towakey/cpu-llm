exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for c in ['いや、3時間売った','いや、父と3時間見た','いや、おととい3時間見た','いや、30メートル見た','いや、3回見た','いや、十十時間見た']:
 srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間立体映画を見なかった');print(c,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
server.shutdown()
