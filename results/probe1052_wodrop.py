exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for c in ['いや、無声映画見た','いや、母と無声映画見た']:
 srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間無声映画を見なかった');print(c,post(c),srv.experience_index.get('無声映画'))
server.shutdown()
