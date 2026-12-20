exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for base in ['昨日二時間無声映画を見なかった','昨日２時間無声映画を見なかった','昨日30分無声映画を見なかった','昨日2時間無声映画を見ませんでした']:
 srv.experience_index.clear();srv.knowledge_index.clear();post(base);print(base,'+ positive',post('いや、無声映画を見た'),srv.experience_index.get('無声映画'))
server.shutdown()
