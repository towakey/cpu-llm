exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
for c in ['いや、3時間無声映画を見た','いや、無声映画を3時間見た','いや、見た']:
 srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間無声映画を見なかった');print(c,post(c),srv.experience_index.get('無声映画'))
srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間無声映画を見なかった');post('いや、無声映画を見た')
for q in ['昨日無声映画を見た？','昨日無声映画を2時間見なかった？','無声映画の経験は？']:print(q,post(q))
print('match inverse',srv.negative_positive_correction_match('無声映画','昨日無声映画を2時間見なかった','無声映画を見た',inverse_positive=True))
print('match plain',srv.negative_positive_correction_match('無声映画','昨日無声映画を2時間見なかった','無声映画を見た'))
print('match wrong',srv.negative_positive_correction_match('無声映画','昨日無声映画を2時間見なかった','無声映画を売った',inverse_positive=True))
server.shutdown()
