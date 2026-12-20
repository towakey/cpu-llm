exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
srv.experience_index.clear();srv.knowledge_index.clear();post('昨日2時間無声映画を見なかった');post('昨日無声映画を見た');print('pre',srv.experience_index.get('無声映画'));print('ack',post('いや、無声映画を見た'),srv.experience_index.get('無声映画'))
server.shutdown()
