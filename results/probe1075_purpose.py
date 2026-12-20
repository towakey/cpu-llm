exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
srv.experience_index.clear();srv.knowledge_index.clear()
post('昨日映画を見に計測館に行った')
print('keys:',{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
for q in ['計測館の経験は？','昨日計測館に行った？','映画の経験は？','昨日映画を見た？','昨日映画を見に計測館に行った？']:
 print(repr(q),post(q))
print('compound topics helper:',srv.event_compound_topics('昨日映画を見に計測館に行った') if hasattr(srv,'event_compound_topics') else 'n/a')
server.shutdown()
